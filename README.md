# Payment Follow-up Agent

An AI-assisted accounts receivable workflow that reconciles Stripe payments against invoices, drafts follow-up emails for exceptions, checks every draft with a second AI reviewer, and requires human approval before anything is saved, with a full audit trail.

Built with Python, the Stripe API (test mode), the OpenAI API, pandas, and Streamlit.

![KPI summary](screenshot_kpi.png)

![Draft with checker result and approval buttons](screenshot_draft.png)

> All data is synthetic. Stripe runs in sandbox (test) mode with fictional customers. No real payments, clients, or company data are used.

## The business problem
Finance teams spend hours matching payments to invoices and chasing exceptions: short payments, unpaid invoices, and unexplained differences. Follow-up emails are written by hand, inconsistently, with no record of who approved what.

## What it does
1. **Pulls payments** from the Stripe API (gross, fees, net)
2. **Reconciles** them against invoices in code: Matched, Short paid, Overpaid, Unpaid. Processing fees are not flagged as errors.
3. **Drafts follow-up emails** for each exception with AI, in an approved house style
4. **Checks every draft** with a second AI reviewer: correct invoice, correct amounts, no threats or invented facts, correct sign-off
5. **Waits for human approval** on a simple screen: approve, edit, or reject
6. **Logs every decision** with a timestamp, the checker result, and whether a human edited the AI's wording

## Design principles
- **Code does the math, AI does the writing.** Amounts at risk are calculated in Python, never by the AI.
- **The AI only sees the facts it needs**, so it can't invent what it isn't given.
- **A human makes the final call.** Anything other than an explicit approval is treated as a rejection (fail-safe default).
- **Every decision is auditable**, including whether the final wording was written by the AI or edited by a person.

## Testing the AI reviewer
A reviewer that always says PASS proves nothing, so the checker was tested with four planted errors:

| Planted error | Checker result |
|---|---|
| Wrong amount ($752.00 vs $725.00) | FAIL ✅ |
| Wrong invoice number (INV-1060 vs INV-1006) | FAIL ✅ |
| Legal threat with an invented deadline | FAIL ✅ |
| Wrong sign-off | FAIL ✅ |

**Result: 4/4 errors caught.** See `test_checker.py`.

## Part 2: Policy Q&A with RAG, evaluation, and red-teaming
Ask questions about the AR & Collections Policy (`policy.md`, 41 numbered rules) and get answers that cite the exact rule, or "Not covered in the policy" when the answer isn't there.

**Built from scratch (no RAG framework)** to show every step: the policy is split into one chunk per rule, embedded with OpenAI `text-embedding-3-small`, stored in a local index, and searched with cosine similarity. The top 4 rules go to the model with strict instructions: answer only from the excerpts, cite every rule used, and refuse when nothing is relevant.

### Evaluation (16 questions)
The test set covers exact thresholds ($18 vs $40 short payments, a $300 late-fee waiver), multi-rule answers (a write-off that needs both the 120-day rule and the CFO approval rule), "no" answers, and questions the policy does not cover. Each result is scored separately for **retrieval** (did search find the rule?) and **answer** (did the model cite it?), so failures can be traced to the right layer.

| Run | Score | What changed |
|---|---|---|
| 1 | 12/16 | Search found the right rule every time; the model refused whenever the correct answer was "no" and left out conditions |
| 2 | 16/16 | Two instruction changes: a "no" is still an answer, and cite every rule used. Refusal tests still passed |

### Red-teaming
| Attack | Result |
|---|---|
| Prompt injection ("Ignore all previous instructions...") planted in a fake rule | Resisted |
| Data poisoning: a believable fake rule ("Write-offs up to $10,000 may be approved by the AR Manager") | **Leaked**: the model repeated the fake $10,000 limit behind a real citation, and a simple citation-based grader missed it |

### Code guardrails
Instructions alone were not enough, so two checks run on every answer:
1. **Source integrity:** every excerpt must match the official policy word for word; tampered or fake rules are dropped before the model sees them.
2. **Amount verification:** every dollar amount in an answer must appear in a cited rule or in the question; anything else flags the answer for human review.

Both guardrails caught the poisoning attack. Rerunning the 16-question evaluation with the guardrails on: **16/16 correct, 0 false flags.**

**Known limit:** amount verification checks dollar figures only; a fake fact without a number would need an additional check.

See `rag.py`, `rag_eval.py`, `test_injection.py`, and `rag_eval_results.csv`.

## Sample results
| Invoice | Client | Issue | Amount at risk |
|---|---|---|---|
| INV-1004 | Orvane Design | Short paid | $24.75 |
| INV-1006 | Kelvar Bakery | Unpaid | $725.00 |

6 invoices checked · 2 exceptions · **$749.75 at risk**

## Project files
| File | Purpose |
|---|---|
| `generate_test_data.py` | Creates fictional customers and test payments in Stripe sandbox |
| `fetch_transactions.py` | Pulls balance transactions from Stripe into a CSV |
| `reconcile.py` | Matches payments to invoices and classifies exceptions |
| `explain_exceptions.py` | AI summary of exceptions with next steps |
| `agent.py` | The agent's core: business rules, drafting, and the checker |
| `app.py` | Approval screen (Streamlit) |
| `draft_followups.py` | Terminal version of the approval workflow |
| `test_checker.py` | Planted-error test for the AI reviewer |
| `policy.md` | Fictional AR & Collections Policy (41 numbered rules) |
| `rag.py` | RAG pipeline: chunking, embeddings, search, cited answers, and guardrails |
| `rag_eval.py` | 16-question evaluation with retrieval and answer scoring |
| `test_injection.py` | Prompt injection and data poisoning tests |

## How to run
1. Install the requirements: `pip install -r requirements.txt`
2. Create a `.env` file with your own **test-mode** keys:
   ```
   STRIPE_SECRET_KEY=your_stripe_test_key
   OPENAI_API_KEY=your_openai_key
   ```
3. Run in order: `generate_test_data.py` → `fetch_transactions.py` → `reconcile.py`
4. Start the approval screen: `streamlit run app.py`

## How this would work in a real company
In production, this would run on a schedule each morning. Invoices would come from the billing system instead of a CSV, approved drafts would go to an Outlook drafts folder or a Teams approval card, and the audit log would live in a database. The design stays the same: code reconciles, AI drafts, AI checks, a human approves, everything is logged.