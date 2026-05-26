from pydantic import BaseModel

# this has to match the model used by the storefront gateway
class CheckoutRequest(BaseModel):
    price_id: str
    quantity: int
    agent_wallet_id: str
    visa_tap_signature: str
    payload_json: str