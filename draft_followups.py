import os
import pandas as pd
from datetime import datetime
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

recon = pd.read_csv("reconciliation.csv")
exceptions = recon[recon["status"] != "Matched"]

instructions = """You draft professional, natural payment follow-up emails for a finance team.
Rules:
- Use only the facts provided. Never invent amounts, dates, or consequences.
- No threats or legal language.
- - Keep it to 3-4 sentences. Tone: polished and courteous, like a formal business letter, but plain and clear.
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


def check_draft(draft, facts):
    response = client.responses.create(
        model="gpt-4o-mini",
        instructions=checker_instructions,
        input=f"FACTS:\n{facts}\n\nEMAIL:\n{draft}",
    )
    return response.output_text.strip()


os.makedirs("drafts", exist_ok=True)
log = []

for _, row in exceptions.iterrows():
    if row["status"] == "Unpaid":
        amount_at_risk = row["invoice_amount"]
        amount_received = 0.0
    else:
        amount_at_risk = row["difference"]
        amount_received = row["gross"]

    facts = (
        f"Client: {row['client']}\n"
        f"Invoice: {row['invoice_number']}\n"
        f"Invoice amount: ${row['invoice_amount']:,.2f}\n"
        f"Amount received: ${amount_received:,.2f}\n"
        f"Issue: {row['status']}\n"
        f"Amount at risk: ${amount_at_risk:,.2f}"
    )

    response = client.responses.create(
        model="gpt-4o-mini",
        temperature=0.2,
        instructions=instructions,
        input=facts,
    )
    draft = response.output_text

    verdict = check_draft(draft, facts)  # NEW: second AI reviews the draft

    print("=" * 60)
    print(draft)
    print("=" * 60)
    print(f"Checker: {verdict}")  # NEW: show the review before you decide

    decision = input("Approve this draft? (y/n): ").strip().lower()

    if decision == "y":
        filename = f"drafts/{row['invoice_number']}.txt"
        with open(filename, "w", encoding="utf-8") as f:
            f.write(draft)
        result = "approved"
    else:
        result = "rejected"

    log.append({
        "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
        "invoice_number": row["invoice_number"],
        "client": row["client"],
        "issue": row["status"],
        "amount_at_risk": round(amount_at_risk, 2),
        "decision": result,
        "checker": verdict,  # NEW: record the checker's verdict in the audit log
    })

log_file = "action_log.csv"
file_exists = os.path.exists(log_file)
pd.DataFrame(log).to_csv(log_file, mode="a", header=not file_exists, index=False)
print("Done. Decisions saved to action_log.csv")