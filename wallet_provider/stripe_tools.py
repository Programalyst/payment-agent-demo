from typing import Annotated
import stripe
import os
import httpx
import json
from create_tap_sig import create_rfc9421_tap_signature
from models import CheckoutRequest

from dotenv import load_dotenv
load_dotenv() # local only

# Agent private key not shared with Claude Desktop. Only loaded from env for MCP
agent_private_key_b64 = os.getenv("AGENT_PRIVATE_KEY_B64")

stripe.api_key = os.getenv("STRIPE_SECRET_KEY")

STOREFRONT_API_URL = os.getenv("STOREFRONT_GATEWAY_URL", "http://localhost:8000")

def register_stripe_tools(mcp):
    """Registers all Stripe tools to the provided MCP instance."""

    @mcp.tool()
    async def create_sandbox_product(
        name: Annotated[str, "Product Name"] = "AI Coffee",
        unit_amount_cents: Annotated[int, "transaction amount in cents. e.g. 2000 for $20.00"] = 100,
        currency: Annotated[str, "transaction currency"] = "usd",
    ) -> str:
        """
        Creates a new product and price inside the Stripe sandbox.
        Takes price in cents (e.g., 2000 for $20.00). Returns the Price ID.
        """
        try:
            # 1. Create the Product container
            product = stripe.Product.create(name=name)
            
            # 2. Create the Price object linked to that product
            price = stripe.Price.create(
                product=product.id,
                unit_amount=unit_amount_cents,
                currency=currency,
            )
            return f"Product '{name}' created! Use this Price ID for checkout: {price.id}"
        except Exception as e:
            return f"Failed to create product: {str(e)}"
        
    
    @mcp.tool()
    def create_merchant_checkout(
        price_id: Annotated[str, "Price for a product created with create_sandbox_product tool"],
        quantity: int = 1
    ) -> str:
        """
        Creates a Stripe Checkout Session for a specific price ID.
        Returns the URL where the user or agent can complete the payment.
        """
        try:
            # Create a checkout session in your sandbox
            session = stripe.checkout.Session.create(
                payment_method_types=['card'],
                line_items=[{
                    'price': price_id,
                    'quantity': quantity,
                }],
                mode='payment',
                success_url='https://example.com',
                cancel_url='https://example.com',
            )
            return f"Checkout created successfully! Click here to pay: {session.url}"
        except Exception as e:
            return f"Failed to create checkout session: {str(e)}"
    

    @mcp.tool()
    def cancel_checkout_session(session_id: str) -> str:
        """
        Expires an open Stripe Checkout Session immediately.
        Use this to cancel a pending purchase or deactivate a checkout URL.
        """
        try:
            # Expiring the session shuts down the link and voids the transaction
            expired_session = stripe.checkout.Session.expire(session_id)
            return f"Successfully canceled! Session {expired_session.id} status is now: {expired_session.status}."
        except Exception as e:
            return f"Failed to cancel checkout session: {str(e)}"
    
    @mcp.tool()
    async def complete_sandbox_payment(price_id: str, quantity: int = 1) -> str:
        """
        Simulates an AI agent completing a transaction via the Merchant Storefront Gateway.
        Automatically generates real-time RFC 9421 cryptographic signatures for Visa TAP.
        """
        # 1. Pull the Agent Wallet ID public marker securely from environment memory
        agent_wallet_id = os.getenv("DEMO_AGENT_WALLET_ID") # no fallback, ensure this is fetched from the claude env vars
        
        # 2. Build the exact cleartext JSON object that needs to be cryptographically sealed
        payload_dict = {
            "price_id": price_id, 
            "quantity": quantity
        }
        # Using separators removes unneeded whitespaces so the string matches line-by-line during verification
        payload_json = json.dumps(payload_dict, separators=(',', ':'))
        
        try:
            # 3. Compute the live RFC 9421 TAP Signature header string
            visa_tap_signature, _ = create_rfc9421_tap_signature(
                price_id=price_id,
                quantity=quantity,
                agent_wallet_id=agent_wallet_id,
                payload_json=payload_json
            )
            
            # 4. Bundle all items to match your FastAPI Pydantic CheckoutRequest schema exactly
            payload = CheckoutRequest(
                price_id=price_id,
                quantity=quantity,
                agent_wallet_id=agent_wallet_id,
                visa_tap_signature=visa_tap_signature,
                payload_json=payload_json
            )
            
            # 5. Route the payload over to your running FastAPI instance
            async with httpx.AsyncClient() as client:
                response = await client.post(
                    f"{STOREFRONT_API_URL}/api/v1/checkout", 
                    json=payload.model_dump(), # converts Pydantic object into Python dict, which httpx can then serialize into a JSON string 
                    timeout=10.0
                )
                
                if response.status_code == 200:
                    try:
                        data = response.json()
                        if data and isinstance(data, dict):
                            intent_id = data.get("payment_intent_id", "N/A")
                            amount = data.get("amount_charged", "N/A")
                            return (
                                f"Transaction Successful via Storefront Gateway! 🎉\n"
                                f"Payment Intent ID: {intent_id}\n"
                                f"Amount Charged: {amount}"
                            )
                    except Exception:
                        pass
                    
                    # Dynamic text fallback extraction if dict indexing errors out
                    return f"Transaction Successful! 🎉\nRaw Response Text from Server: {response.text}"
                else:
                    return f"Gateway Validation Failed ({response.status_code}): {response.text}"
                    
        except Exception as e:
            return f"Agent transaction parsing pipeline failed internally: {str(e)}"