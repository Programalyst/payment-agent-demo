import base64
from fastapi import HTTPException

# Visa's response format
MOCK_VISA_JWKS_RESPONSE = {
    "keys": [
        {
          "kty": "OKP",
          "crv": "Ed25519",
          "kid": "mock_visa_tap_agent_01", # Must match the env variable in claude_desktop_config.json
          "x": "2qagwulO5MtCm87qwJpYpgRpuTdGqQ339yazn/LCN8U=", # base64 encoded public key
          "use": "sig",
          "alg": "EdDSA"
        }
    ]
}

async def fetch_public_key_from_visa_directory(agent_wallet_id: str) -> str:
    """
    Simulates the exact production lookup against the Visa TAP registry by
    parsing a localized JWKS payload in memory.
    """
    # Simulate looping through Visa's array payload
    for key_entry in MOCK_VISA_JWKS_RESPONSE["keys"]:
        if key_entry.get("kid") == agent_wallet_id:
            return key_entry.get("x")
            
    raise HTTPException(status_code=401, detail="Agent identity validation failed.")
