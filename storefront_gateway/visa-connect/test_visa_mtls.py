import os
import json
import httpx
import asyncio
import uuid

from dotenv import load_dotenv
load_dotenv()

# 1. Basic Authentication credentials from the Visa Developer dashboard
VISA_USER_NAME = os.getenv("VISA_USER_NAME", "YOUR_INBOUND_USERNAME").strip()
VISA_PASSWORD = os.getenv("VISA_PASSWORD", "YOUR_INBOUND_PASSWORD").strip()

# 2. Paths to the .pem files downloaded from Visa Developer dashboard
CERT_FILE_PATH = "./credentials/client_cert.pem"
KEY_FILE_PATH = "./credentials/privateKey-c7a7f189.pem"

async def test_visa_tap_via_mtls():
    """
    Executes a pure mTLS connection to the Visa Sandbox TAP endpoint
    using combined certificate transport and HTTP Basic Auth.
    """
    url = "https://sandbox.api.visa.com/v1/trustedAgentProtocol"
    
    print("Initiating Mutual TLS + Basic Auth handshake...")
    print(f"Target URL: {url}")

    # Configure the transport layer certificates
    client_certs = (CERT_FILE_PATH, KEY_FILE_PATH)
    
    # Configure application layer HTTP Basic Authentication
    basic_auth = httpx.BasicAuth(username=VISA_USER_NAME, password=VISA_PASSWORD)
    
    headers = {
        "Accept": "application/json",
        "x-client-transaction-id": str(uuid.uuid4()),
        "x-request-id": str(uuid.uuid4()),
    }
    
    async with httpx.AsyncClient(cert=client_certs, auth=basic_auth) as client:
        try:
            # Simple HTTP GET request. No complex custom hashing required by the X-PAY token
            response = await client.get(url, headers=headers, timeout=10.0)
            
            if response.status_code == 200:
                print("\n🎉 SUCCESS! Two-Way SSL Authenticated completely!")
                print("--- Visa Response ---")
                print(json.dumps(response.json(), indent=2))
                print("--------------------")
            else:
                print(f"\n❌ Request Rejected: HTTP {response.status_code}")
                print(response.headers)
                print("--- Error Body ---")
                print(response.text)
                print("------------------")
                
        except httpx.ConnectError as cert_err:
            print(f"\n❌ TLS Handshake Failed: {str(cert_err)}")
            print("Check that your CERT_FILE_PATH and KEY_FILE_PATH are correct.")
        except httpx.RequestError as err:
            print(f"\n❌ Physical Network Connection Failure: {str(err)}")

if __name__ == "__main__":
    asyncio.run(test_visa_tap_via_mtls())