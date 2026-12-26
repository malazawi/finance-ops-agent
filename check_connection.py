import os
import stripe
from dotenv import load_dotenv

load_dotenv()
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

balance = stripe.Balance.retrieve()

print("Connected to Stripe!")
print("Available:", balance.available)
print("Pending:", balance.pending)