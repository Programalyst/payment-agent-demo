from typing import Annotated
import stripe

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