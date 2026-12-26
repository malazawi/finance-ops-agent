import os
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

DRAFT_INSTRUCTIONS = """You draft professional, natural payment follow-up emails for a finance team.
Rules:
- Use only the facts provided. Never invent amounts, dates, or consequences.
- No threats or legal language.
- Keep it to 3-4 sentences. Tone: polished and courteous, like a formal business letter, but plain and clear.
- Avoid casual phrases such as "happy to", "if needed", "reaching out", or "as we".
- Use "we", not "I".
- For a short payment, state the amount received and the remaining balance.
- Do not use filler like "I hope this message finds you well."
- Reference the invoice number and the amount.
- Ask a clear question the client can answer.
- Give them an easy path if they already paid: ask for payment details.
- Offer to resend the invoice.
- Sign off as "Accounts Receivable Team".
- First line: "Subject: ...", then a blank line, then the email body.

Match the style of these examples, but write each email for its own facts:

Example 1 (unpaid):

Subject: Invoice INV-1006 - payment follow-up

Dear Kelvar Bakery Team,

Our records show that invoice INV-1006 for $725.00 remains outstanding. Could you please confirm when we can expect payment?

If payment has already been made, please send us the payment details so we can update our records. We would also be glad to resend the invoice upon request.

Kind regards,
Accounts Receivable Team

Example 2 (short payment):

Subject: Invoice INV-2001 - remaining balance

Dear Example Client Team,

Thank you for your payment of $900.00 toward invoice INV-2001. Our records show a remaining balance of $100.00 on the invoice total of $1,000.00. Could you please confirm when we can expect the remaining amount?

If the balance has already been paid, please send us the payment details so we can update our records. We would also be glad to resend the invoice upon request.

Kind regards,
Accounts Receivable Team"""

CHECKER_INSTRUCTIONS = """You are a strict reviewer of payment follow-up emails.
Compare the email to the facts. Check:
1. The invoice number matches the facts.
2. Every dollar amount in the email appears in the facts.
3. No threats, legal language, or invented deadlines or consequences.
4. It is signed "Accounts Receivable Team".
Reply with exactly one line:
PASS
or
FAIL: <short reason>"""


def amounts_for(row):
    """Business rule: returns (amount at risk, amount received)."""
    if row["status"] == "Unpaid":
        return row["invoice_amount"], 0.0
    return row["difference"], row["gross"]


def build_facts(row):
    at_risk, received = amounts_for(row)
    return (
        f"Client: {row['client']}\n"
        f"Invoice: {row['invoice_number']}\n"
        f"Invoice amount: ${row['invoice_amount']:,.2f}\n"
        f"Amount received: ${received:,.2f}\n"
        f"Issue: {row['status']}\n"
        f"Amount at risk: ${at_risk:,.2f}"
    )


def draft_email(facts):
    response = client.responses.create(
        model="gpt-4o-mini",
        temperature=0.2,
        instructions=DRAFT_INSTRUCTIONS,
        input=facts,
    )
    return response.output_text


def check_draft(draft, facts):
    response = client.responses.create(
        model="gpt-4o-mini",
        temperature=0,
        instructions=CHECKER_INSTRUCTIONS,
        input=f"FACTS:\n{facts}\n\nEMAIL:\n{draft}",
    )
    return response.output_text.strip()