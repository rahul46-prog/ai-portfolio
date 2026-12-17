import json, os, sys
import pandas as pd
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from engine import execute_query_plan, prepare_dataframe, NOT_FOUND_MSG, NO_MATCH_MSG

df = prepare_dataframe(pd.read_csv("data/sales_transactions.csv"))
P = lambda **k: {"answerable": True, "filters": [], "group_by": [], "metric": "revenue", "agg": "sum", **k}

def test_total_revenue():
    r, _ = execute_query_plan(df, P())
    assert r.iloc[0, 0] == round((df.units * df.unit_price).sum(), 2)

def test_top_region_march():
    r, _ = execute_query_plan(df, P(filters=[{"column":"order_date","op":"month","value":3}], group_by=["region"], sort_by="revenue", limit=1))
    exp = df[df.order_date.dt.month == 3].groupby("region").revenue.sum().idxmax()
    assert r.iloc[0]["region"] == exp

def test_units_by_category():
    r, _ = execute_query_plan(df, P(metric="units", group_by=["product_category"]))
    assert dict(zip(r.product_category, r.units)) == df.groupby("product_category").units.sum().to_dict()

def test_top_salesperson():
    r, _ = execute_query_plan(df, P(group_by=["salesperson"], sort_by="revenue", limit=1))
    assert r.iloc[0]["salesperson"] == df.groupby("salesperson").revenue.sum().idxmax()

def test_avg_price_electronics_case_insensitive():
    for v in ("Electronics", "electronics"):
        r, _ = execute_query_plan(df, P(filters=[{"column":"product_category","op":"==","value":v}], metric="unit_price", agg="mean"))
        assert r.iloc[0, 0] == round(df[df.product_category=="Electronics"].unit_price.mean(), 2)

def test_count_west_lowercase():
    r, _ = execute_query_plan(df, P(filters=[{"column":"region","op":"==","value":"west"}], metric="order_id", agg="count"))
    assert r.iloc[0, 0] == (df.region == "West").sum()

def test_top3_south():
    r, _ = execute_query_plan(df, P(filters=[{"column":"region","op":"==","value":"South"}], group_by=["product_category"], sort_by="revenue", limit=3))
    assert len(r) == 3 and r.revenue.is_monotonic_decreasing

def test_unanswerable():
    assert execute_query_plan(df, {"answerable": False}) == (None, NOT_FOUND_MSG)
    assert execute_query_plan(df, P(metric="profit"))[1] == NOT_FOUND_MSG
    assert execute_query_plan(df, P(group_by=["customer_age"]))[1] == NOT_FOUND_MSG

def test_future_month():
    r, msg = execute_query_plan(df, P(filters=[{"column":"order_date","op":"year","value":2028},{"column":"order_date","op":"month","value":12}]))
    assert msg == NO_MATCH_MSG and r.empty

def test_robustness_to_sloppy_llm_output():
    assert execute_query_plan(df, P(filters=None, group_by=None))[1] is None
    assert execute_query_plan(df, P(group_by="region"))[1] is None
    assert execute_query_plan(df, P(filters=[{"column":"units","op":">","value":"10"}]))[1] is None
    assert execute_query_plan(df, P(filters=[{"column":"units","op":"LIKE","value":"1"}]))[1] == NOT_FOUND_MSG
    assert execute_query_plan(df, P(metric="region", agg="sum"))[1] == NOT_FOUND_MSG
    assert execute_query_plan(df, P(limit="abc"))[1] is None
