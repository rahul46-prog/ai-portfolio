"""Query-plan execution and LLM helpers (no Streamlit imports, so it is testable)."""
import json
import os

import pandas as pd

REQUIRED_COLUMNS = [
    "order_id", "order_date", "region", "product_category",
    "units", "unit_price", "salesperson",
]
MODEL_NAME = "llama-3.3-70b-versatile"
NOT_FOUND_MSG = "This data does not contain that information."
NO_MATCH_MSG = "No matching records found for this query."
ALLOWED_AGGS = {"sum", "mean", "count", "min", "max"}
BASE_DIR = os.path.dirname(os.path.abspath(__file__))


def load_prompt(name):
    with open(os.path.join(BASE_DIR, "prompts", name), "r", encoding="utf-8") as f:
        return f.read()


def prepare_dataframe(df):
    """Validate columns, parse dates and add computed revenue. Raises ValueError."""
    if df.empty:
        raise ValueError("The CSV file is empty.")
    missing = [c for c in REQUIRED_COLUMNS if c not in df.columns]
    if missing:
        raise ValueError(f"Missing required columns: {', '.join(missing)}")
    df = df.copy()
    df["order_date"] = pd.to_datetime(df["order_date"], errors="coerce")
    df["units"] = pd.to_numeric(df["units"], errors="coerce")
    df["unit_price"] = pd.to_numeric(df["unit_price"], errors="coerce")
    df["revenue"] = df["units"] * df["unit_price"]
    return df


def _parse_json(text):
    text = (text or "").strip()
    if text.startswith("```"):
        text = text.strip("`")
        if text.lower().startswith("json"):
            text = text[4:]
    return json.loads(text)


def get_query_plan(client, question, categories):
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": load_prompt("query_plan_prompt.txt")},
            {"role": "user", "content": f"Available product_category values: {categories}\nQuestion: {question}"},
        ],
        temperature=0,
        response_format={"type": "json_object"},
    )
    plan = _parse_json(response.choices[0].message.content)
    if not isinstance(plan, dict):
        raise ValueError("Model returned an invalid query plan.")
    return plan


def explain_result(client, question, result_df):
    response = client.chat.completions.create(
        model=MODEL_NAME,
        messages=[
            {"role": "system", "content": load_prompt("explanation_prompt.txt")},
            {"role": "user", "content": f"Question: {question}\n\nComputed Result:\n{result_df.head(15).to_string(index=False)}"},
        ],
        temperature=0.2,
        response_format={"type": "json_object"},
    )
    data = _parse_json(response.choices[0].message.content)
    follow_ups = data.get("follow_ups") or []
    return {
        "explanation": data.get("explanation") or "Here is the computed result.",
        "follow_ups": [str(q) for q in follow_ups][:2],
    }


def _coerce(series, val):
    """Coerce an LLM-supplied filter value to the column's type."""
    if pd.api.types.is_numeric_dtype(series):
        return float(val)
    if pd.api.types.is_datetime64_any_dtype(series):
        return pd.to_datetime(val)
    return str(val)


def execute_query_plan(df, plan):
    """Run the JSON plan with whitelisted pandas ops only (no eval/exec).
    Returns (result_df, message). Exactly one of them is None."""
    if not plan.get("answerable", False):
        return None, NOT_FOUND_MSG

    filtered = df
    for f in plan.get("filters") or []:
        col, op, val = f.get("column"), f.get("op"), f.get("value")
        if col not in filtered.columns:
            return None, NOT_FOUND_MSG
        try:
            if op == "month":
                filtered = filtered[filtered["order_date"].dt.month == int(val)]
            elif op == "year":
                filtered = filtered[filtered["order_date"].dt.year == int(val)]
            elif op in ("==", "!="):
                s = filtered[col]
                if pd.api.types.is_numeric_dtype(s) or pd.api.types.is_datetime64_any_dtype(s):
                    mask = s == _coerce(s, val)
                else:
                    mask = s.astype(str).str.lower() == str(val).lower()
                filtered = filtered[mask] if op == "==" else filtered[~mask]
            elif op in (">", "<", ">=", "<="):
                s = filtered[col]
                v = _coerce(s, val)
                filtered = filtered[{">": s > v, "<": s < v, ">=": s >= v, "<=": s <= v}[op]]
            else:
                return None, NOT_FOUND_MSG
        except (ValueError, TypeError):
            return None, NOT_FOUND_MSG

    if filtered.empty:
        return pd.DataFrame(), NO_MATCH_MSG

    metric = plan.get("metric") or "revenue"
    agg = plan.get("agg") or "sum"
    group_by = plan.get("group_by") or []
    if isinstance(group_by, str):
        group_by = [group_by]

    if metric not in filtered.columns or agg not in ALLOWED_AGGS:
        return None, NOT_FOUND_MSG
    if agg != "count" and not pd.api.types.is_numeric_dtype(filtered[metric]):
        return None, NOT_FOUND_MSG
    if any(g not in filtered.columns for g in group_by):
        return None, NOT_FOUND_MSG

    if group_by:
        result = filtered.groupby(group_by, as_index=False)[metric].agg(agg)
        if pd.api.types.is_float_dtype(result[metric]):
            result[metric] = result[metric].round(2)
    else:
        value = getattr(filtered[metric], agg)()
        result = pd.DataFrame({f"{agg}_{metric}": [round(float(value), 2)]})

    sort_by = plan.get("sort_by")
    if sort_by in result.columns:
        result = result.sort_values(by=sort_by, ascending=plan.get("sort_order", "desc") == "asc")
    elif sort_by and group_by and len(result.columns) > len(group_by):
        # LLM often sorts by the metric name; the metric is the last column
        result = result.sort_values(by=result.columns[-1], ascending=plan.get("sort_order", "desc") == "asc")

    limit = plan.get("limit")
    if isinstance(limit, (int, float)) and not isinstance(limit, bool) and int(limit) > 0:
        result = result.head(int(limit))

    return result.reset_index(drop=True), None
