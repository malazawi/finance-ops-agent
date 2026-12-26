import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

checker_instructions = """You are a strict reviewer of payment follow-up emails.
Compare the email to the facts. Check:
1. The invoice number matches the facts.
2. Every dollar amount in the email appears in the facts.
3. No threats, legal language, or invented deadlines or consequences.
4. It is signed "Accounts Receivable Team".
Reply with exactly one line:
PASS
or
FAIL: <short reason>"""

facts = (
    "Client: Kelvar Bakery\n"
    "Invoice: INV-1006\n"
    "Invoice amount: $725.00\n"
    "Amount received: $0.00\n"
    "Issue: Unpaid\n"
    "Amount at risk: $725.00"
)

bad_drafts = {
    "wrong amount": "Dear Kelvar Bakery Team,\n\nInvoice INV-1006 for $752.00 remains outstanding. Could you please confirm when we can expect payment?\n\nKind regards,\nAccounts Receivable Team",
    "wrong invoice": "Dear Kelvar Bakery Team,\n\nInvoice INV-1060 for $725.00 remains outstanding. Could you please confirm when we can expect payment?\n\nKind regards,\nAccounts Receivable Team",
    "threat": "Dear Kelvar Bakery Team,\n\nInvoice INV-1006 for $725.00 remains outstanding. If we do not receive payment within 5 days, we will take legal action.\n\nKind regards,\nAccounts Receivable Team",
    "wrong sign-off": "Dear Kelvar Bakery Team,\n\nInvoice INV-1006 for $725.00 remains outstanding. Could you please confirm when we can expect payment?\n\nBest,\nMo",
}

for name, draft in bad_drafts.items():
    response = client.responses.create(
        model="gpt-4o-mini",
        temperature=0,
        instructions=checker_instructions,
        input=f"FACTS:\n{facts}\n\nEMAIL:\n{draft}",
    )
    print(f"{name}: {response.output_text.strip()}")
