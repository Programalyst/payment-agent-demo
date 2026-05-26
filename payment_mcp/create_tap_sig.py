import os
import time
import base64
from cryptography.hazmat.primitives.asymmetric import ed25519

def create_rfc9421_tap_signature(
    price_id: str, 
    quantity: int, 
    agent_wallet_id: str, 
    payload_json: str
) -> tuple[str, str]:
    """
    Constructs an RFC 9421 Signature Base for a merchant checkout request,
    signs it using an Ed25519 Private Key, and returns a valid TAP signature.
    """
    # 1. Load the mock agent private key from your Claude Desktop environment
    private_key_b64 = os.getenv("AGENT_PRIVATE_KEY_B64")
    if not private_key_b64:
        raise RuntimeError("Missing AGENT_PRIVATE_KEY_B64 environment variable.")
        
    private_key_bytes = base64.b64decode(private_key_b64)
    private_key = ed25519.Ed25519PrivateKey.from_private_bytes(private_key_bytes)
    
    # 2. Establish required RFC 9421 tracking parameters
    created_timestamp = str(int(time.time()))
    
    # 3. Construct the strict "Signature Base" string
    # Order, exact formatting, newlines (\n), and lowercase component tags matter completely.
    signature_base = (
        f'"price-id": {price_id}\n'
        f'"quantity": {quantity}\n'
        f'"agent-wallet-id": {agent_wallet_id}\n'
        f'"payload-json": {payload_json}\n'
        f'"@created": {created_timestamp}'
    )
    
    # 4. Cryptographically sign the signature base block
    raw_signature_bytes = private_key.sign(signature_base.encode('utf-8'))
    
    # 5. Encode the raw binary signature to standard Base64
    base64_signature = base64.b64encode(raw_signature_bytes).decode('utf-8')
    
    # 6. Format the complete RFC 9421 dictionary header layout
    # This provides the key identifier (kid) and metadata parameters to the receiver
    rfc9421_header = (
        f'sig1=: {base64_signature} :;'
        f'keyid="{agent_wallet_id}";'
        f'alg="ed25519";'
        f'created={created_timestamp}'
    )
    
    return rfc9421_header, created_timestamp
