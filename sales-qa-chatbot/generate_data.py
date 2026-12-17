import os
import random
import pandas as pd
from datetime import datetime, timedelta

os.makedirs("data", exist_ok=True)

random.seed(42)

regions = ["North", "South", "East", "West"]
categories = ["Electronics", "Furniture", "Office Supplies", "Accessories", "Software"]
salespeople = [
    "Aarav Sharma", "Priya Nair", "Rohan Verma", "Ananya Iyer",
    "Karthik Reddy", "Sneha Patel", "Vikram Singh", "Meera Joshi"
]

start_date = datetime(2025, 1, 1)
rows = []

for i in range(1, 251):
    order_date = start_date + timedelta(days=random.randint(0, 364))
    category = random.choice(categories)
    unit_price = {
        "Electronics": random.randint(5000, 45000),
        "Furniture": random.randint(3000, 25000),
        "Office Supplies": random.randint(200, 2000),
        "Accessories": random.randint(500, 4000),
        "Software": random.randint(1500, 12000),
    }[category]

    rows.append({
        "order_id": f"ORD-{1000 + i}",
        "order_date": order_date.strftime("%Y-%m-%d"),
        "region": random.choice(regions),
        "product_category": category,
        "units": random.randint(1, 20),
        "unit_price": unit_price,
        "salesperson": random.choice(salespeople),
    })

df = pd.DataFrame(rows)
df.to_csv("data/sales_transactions.csv", index=False)
print("Generated data/sales_transactions.csv with 250 rows.")
