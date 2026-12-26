import os
import pandas as pd
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

recon = pd.read_csv("reconciliation.csv")
exceptions = recon[recon["status"] != "Matched"]
exceptions_text = exceptions.to_string(index=False)

instructions = """You are a finance operations assistant reviewing a Stripe payment reconciliation.
Rules:
- Use only the data provided. Never invent amounts, dates, or reasons.
- Stripe processing fees are expected and are not errors.
- For each exception, give the invoice, client, issue, dollar amount, and a recommended next step.
- If you don't know why something happened, say so instead of guessing.
- For an unpaid invoice, the amount at risk is the full invoice amount.
- For a short payment, the amount at risk is the difference.
- Suggest a specific next step: for short payments, ask the client whether the difference was a dispute, a deduction, or an error; for unpaid invoices, send a payment reminder that references the invoice number and due amount.
- Write plain text with no Markdown symbols.
Keep it short and clear for a finance manager."""

response = client.responses.create(
    model="gpt-4o-mini",
    instructions=instructions,
    input=f"Here are the reconciliation exceptions:\n{exceptions_text}",
)

print(response.output_text)