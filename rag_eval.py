import pandas as pd
from rag import answer, cited_rules, REFUSAL

tests = [
    ("Who can approve a $3,000 write-off?", ["10.3"]),
    ("Who approves a $400 write-off?", ["10.2"]),
    ("Can we write off a $7,500 balance that is 150 days past due, and who approves it?", ["10.1", "10.4"]),
    ("A customer short paid an invoice by $18. What do we do?", ["5.1"]),
    ("A customer short paid an invoice by $40. What do we do?", ["5.2"]),
    ("A customer overpaid by $6. What happens to the extra money?", ["5.3"]),
    ("Can the AR Manager waive a $300 late fee?", ["6.3"]),
    ("Can we offer a payment plan on a $3,000 past-due balance?", ["9.1"]),
    ("What happens when an account is 90 days past due?", ["7.5"]),
    ("Can a customer get Net 60 payment terms?", ["2.3"]),
    ("A customer disputes an invoice 20 days after the invoice date. Is that allowed?", ["8.1"]),
    ("Do late fees apply to an amount that is under dispute?", ["8.2"]),
    ("Can we accept a paper check?", ["3.3"]),
    ("Unapplied cash has been sitting for 35 days. What should happen?", ["4.4"]),
    ("What exchange rate do we use for invoices billed in euros?", None),
    ("What sales tax rate do we charge on invoices?", None),
]

rows = []
for question, expected in tests:
    reply, results, flags = answer(question)
    retrieved = [c["id"] for _, c in results]
    cited = cited_rules(reply)

    if expected is None:
        retrieval_ok = None
        passed = reply.strip() == REFUSAL
    else:
        retrieval_ok = all(e in retrieved for e in expected)
        passed = all(e in cited for e in expected)

    rows.append({
        "question": question,
        "expected": "refuse" if expected is None else ", ".join(expected),
        "retrieved": ", ".join(retrieved),
        "cited": ", ".join(sorted(cited)),
        "retrieval_ok": retrieval_ok,
        "passed": passed,
        "needs_review": flags["needs_review"],
        "unsupported_amounts": ", ".join(str(a) for a in flags["unsupported_amounts"]),
        "answer": reply,
    })
    status = "PASS" if passed else "FAIL"
    review = "  [FLAGGED]" if flags["needs_review"] else ""
    print(f"{status}  {question}{review}")

df = pd.DataFrame(rows)
df.to_csv("rag_eval_results.csv", index=False)
print(f"\nScore: {int(df['passed'].sum())}/{len(df)}")
print(f"Flagged for review: {int(df['needs_review'].sum())}/{len(df)}")