import pandas as pd

invoices = pd.read_csv("invoices.csv")
stripe_tx = pd.read_csv("stripe_transactions.csv")

stripe_tx["invoice_number"] = stripe_tx["description"].str.replace("Payment for ", "")

recon = invoices.merge(
    stripe_tx[["invoice_number", "gross", "fee", "net"]],
    on="invoice_number",
    how="left",
)

recon["difference"] = (recon["invoice_amount"] - recon["gross"]).round(2)

def get_status(row):
    if pd.isna(row["gross"]):
        return "Unpaid"
    elif row["difference"] == 0:
        return "Matched"
    elif row["difference"] > 0:
        return "Short paid"
    else:
        return "Overpaid"

recon["status"] = recon.apply(get_status, axis=1)

print(recon)
recon.to_csv("reconciliation.csv", index=False)