import os
import stripe
import pandas as pd
from dotenv import load_dotenv

load_dotenv()
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

transactions = stripe.BalanceTransaction.list(limit=100)

rows = []
for t in transactions.data:
    rows.append({
        "date": pd.to_datetime(t.created, unit="s"),
        "type": t.type,
        "gross": t.amount / 100,
        "fee": t.fee / 100,
        "net": t.net / 100,
        "description": t.description,
    })

df = pd.DataFrame(rows)
print(df)
print("Total gross:", df["gross"].sum())
print("Total fees:", df["fee"].sum())
print("Total net:", df["net"].sum())

df.to_csv("stripe_transactions.csv", index=False)