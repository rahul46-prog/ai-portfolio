# Test Log (AI-05: Sales Data Q&A Chatbot)

Run each test input against `data/sales_transactions.csv`, cross-check 5 numerical answers manually in Excel/Google Sheets, and update the Status & Notes columns.

| # | Test Input | Expected Behaviour | Status (Pass/Fail) | Manual Check / Notes |
|---|---|---|---|---|
| 1 | What is the total revenue? | Returns single sum of `revenue` computed by Pandas | Pending | Cross-check #1 in spreadsheet |
| 2 | Top region in March? | Filters `order_date` month == 3, groups by `region`, sorts desc | Pending | Cross-check #2 in spreadsheet |
| 3 | Total units sold by product category? | Groups by `product_category`, sums `units` | Pending | Cross-check #3 in spreadsheet |
| 4 | Who is the top salesperson by revenue? | Groups by `salesperson`, sums `revenue`, top 1 | Pending | Cross-check #4 in spreadsheet |
| 5 | Average unit price for Electronics? | Filters `product_category == Electronics`, mean of `unit_price` | Pending | Cross-check #5 in spreadsheet |
| 6 | How many orders were placed in the West region? | Filters `region == West`, counts `order_id` | Pending | |
| 7 | Top 3 categories by revenue in South region? | Filters `region == South`, groups by `product_category`, limit 3 | Pending | |
| 8 | What is the total profit? *(Edge case: missing column)* | Replies: `This data does not contain that information.` | Pending | |
| 9 | What were the sales in December 2028? *(Edge case: future month)* | Returns `No matching records found for this query.` | Pending | |
| 10 | Show customer age breakdown *(Edge case: missing column)* | Replies: `This data does not contain that information.` | Pending | |

## Prompt Improvement & Re-Test
- **Change made:** *(Document ONE specific prompt edit you made in `prompts/query_plan_prompt.txt` or `prompts/explanation_prompt.txt`)*
- **Re-test result:** *(Honestly report whether it improved accuracy or formatting)*

## Automated verification (offline, no LLM)
`python -m pytest tests` runs the query-plan executor for all 10 scenarios above against independent pandas calculations, plus UI tests with a mocked Groq client. Live-LLM planning quality (whether the model emits the right plan for each wording) still needs a manual run with your own GROQ_API_KEY.
