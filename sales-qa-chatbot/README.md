# Sales Data Q&A Chatbot (AI-05)

## 1. Problem & Dataset Source
Managers need a fast, reliable way to query sales transaction data in plain English without writing code or risking AI-hallucinated numbers.
- **Dataset:** Synthetic 250-row dataset (`data/sales_transactions.csv`) generated via `generate_data.py`.
- **Columns:** `order_id`, `order_date`, `region`, `product_category`, `units`, `unit_price`, `salesperson`, and computed `revenue` (`units * unit_price`).

## 2. AI Workflow & Prompts
1. **Query Planning (`prompts/query_plan_prompt.txt`):** The user's question and column schema are sent to the Groq API to produce a strict JSON query plan (filters, grouping, metric, aggregation, sorting, limit).
2. **Safe Execution (`engine.py`):** Pandas executes the JSON plan using explicit whitelisted operations. No `eval()` or `exec()` is ever used.
3. **Explanation (`prompts/explanation_prompt.txt`):** Only the small computed result table (never the full CSV) is sent back to the Groq API to generate a 1–2 sentence explanation in INR and 2 follow-up questions.

## 3. Model Used
- **Provider:** Groq API
- **Model:** `llama-3.3-70b-versatile`

## 4. How to Run Locally
```bash
python -m venv venv
# Windows: venv\Scripts\activate
# Mac/Linux: source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Add your GROQ_API_KEY inside .env
streamlit run app.py
```
The app loads the bundled sample data automatically; uploading a CSV in the sidebar is optional.

Run the automated tests (no API key needed): `pip install pytest && python -m pytest tests`

## 5. Test Results & Improvement
- Full test results are recorded in `test-log.md` (10 test cases including missing-column and future-month edge cases).
- Document your 1 prompt improvement and re-test outcome in `test-log.md` and summarize it here before final submission.

## Project layout
- `app.py` – Streamlit chat frontend (sidebar, metrics, chat, example questions)
- `engine.py` – query-plan execution and Groq calls (no UI code)
- `tests/` – engine tests (the 10 test-log cases vs. independent pandas math) and UI tests with a mocked Groq client

## 6. Responsible AI Checks
- Zero use of `eval()` or `exec()` on AI output.
- All aggregations, counts, and filters are computed strictly by Pandas; the LLM never calculates or guesses numbers.
- Out-of-scope questions return: `"This data does not contain that information."`
- Only synthetic data is used; no personal or confidential records are uploaded.
- API keys are stored only in `.env` (gitignored) or Streamlit Community Cloud Secrets.

## 7. Live App Link
- **Streamlit Community Cloud:** *(Paste your deployed Streamlit URL here)*
