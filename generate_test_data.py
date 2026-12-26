import os
import stripe
from dotenv import load_dotenv

load_dotenv()
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

payments = [
    ("Kelvar Bakery", 1250.00, "INV-1001"),
    ("Tessaro Fitness", 480.50, "INV-1002"),
    ("Brimwell Dental", 2300.00, "INV-1003"),
    ("Orvane Design", 975.25, "INV-1004"),
    ("Quillan Logistics", 3100.00, "INV-1005"),
]

for name, amount, invoice in payments:
    customer = stripe.Customer.create(name=name, email="billing@example.com")
    payment = stripe.PaymentIntent.create(
        amount=int(round(amount * 100)),
        currency="usd",
        customer=customer.id,
        payment_method="pm_card_bypassPending",
                automatic_payment_methods={"enabled": True, "allow_redirects": "never"},
        confirm=True,
        description=f"Payment for {invoice}",
        metadata={"invoice_number": invoice},
    )
    print(name, invoice, amount, payment.status)