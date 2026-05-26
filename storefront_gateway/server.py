import os
import json
import base64
from fastapi import FastAPI, HTTPException, status
from fastapi.responses import JSONResponse

import stripe
from cryptography.hazmat.primitives.asymmetric import ed25519
from cryptography.exceptions import InvalidSignature

from mock_visa_directory import fetch_public_key_from_visa_directory
from models import CheckoutRequest

from dotenv import load_dotenv

load_dotenv() # local only

app = FastAPI(title="Production-Grade Storefront Gateway (Visa TAP Integrated)")
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")


@app.post("/api/v1/checkout")
async def process_agent_checkout(request: CheckoutRequest):
    # --- 1. LIVE VISA TAP VALIDATION ---
    # Fetch agent's public key (Base64URL 'x' coordinate from JWKS)
    agent_public_key_b64url = await fetch_public_key_from_visa_directory(request.agent_wallet_id)
    
    try:
        # Decode the public key ('x' coordinate) from your mock registry file
        padded_x = agent_public_key_b64url + "=" * (4 - len(agent_public_key_b64url) % 4)
        public_key_bytes = base64.urlsafe_b64decode(padded_x)
        public_key = ed25519.Ed25519PublicKey.from_public_bytes(public_key_bytes)
        
        # Extract out the signature content safely
        header_parts = request.visa_tap_signature.split(";")
        sig_part = header_parts[0]  # Extracts 'sig1=: [signature] :'
        
        # Use split to peel away the 'sig1=:' and inner colons, then aggressively strip whitespaces
        if "=:" in sig_part:
            clean_base64_sig = sig_part.split("=:")[1].replace(":", "").strip()
        else:
            clean_base64_sig = sig_part.replace("sig1=", "").replace(":", "").strip()
            
        # Re-apply any missing padding to ensure standard base64 decoding passes smoothly
        missing_padding = len(clean_base64_sig) % 4
        if missing_padding:
            clean_base64_sig += "=" * (4 - missing_padding)
            
        signature_bytes = base64.b64decode(clean_base64_sig)
        
        # Extract out the creation timestamp metric
        created_timestamp = None
        for part in header_parts:
            clean_part = part.strip()
            if clean_part.startswith("created="):
                created_timestamp = clean_part.split("=")[1].replace('"', '').strip()
                
        if not created_timestamp:
            raise ValueError("Missing 'created' parameter in TAP signature header layout configuration.")

        # Reconstruct the exact multi-line signature base string
        signature_base = (
            f'"price-id": {request.price_id}\n'
            f'"quantity": {request.quantity}\n'
            f'"agent-wallet-id": {request.agent_wallet_id}\n'
            f'"payload-json": {request.payload_json}\n'
            f'"@created": {created_timestamp}'
        )
        
        # Run the mathematical verification algorithm check
        public_key.verify(signature_bytes, signature_base.encode('utf-8'))
        print("🚀 Cryptographic Verification Successful!")

    except (InvalidSignature, ValueError, TypeError, IndexError) as crypto_err:
        print(f"❌ Verification Crash: {str(crypto_err)}")
        raise HTTPException(
            status_code=401, 
            detail=f"Visa TAP Verification Failed: {str(crypto_err)}"
        )

    # --- 2. INTEGRITY CHECK (Restored) ---
    parsed_payload = json.loads(request.payload_json)
    if parsed_payload.get("price_id") != request.price_id or parsed_payload.get("quantity") != request.quantity:
        raise HTTPException(status_code=400, detail="Security Alert: Cleartext parameters tampered.")

    # --- 3. LIVE STRIPE SANDBOX SETTLEMENT (Restored) ---
    try:
        price_obj = stripe.Price.retrieve(request.price_id)
        total_amount = price_obj.unit_amount * request.quantity
        
        payment_intent = stripe.PaymentIntent.create(
            amount=total_amount,
            currency=price_obj.currency,
            payment_method="pm_card_visa", 
            confirm=True,
            automatic_payment_methods={
                "enabled": True,
                "allow_redirects": "never"  # Crucial for purely programmatic agent checkouts
            },
            metadata={
                "visa_tap_status": "VERIFIED_LIVE_VIA_VDP",
                "agent_wallet_id": request.agent_wallet_id
            }
        )
        
        # Explicit JSONResponse ensures Claude Desktop reads the full body
        return JSONResponse(
            status_code=status.HTTP_200_OK,
            content={
                "status": "success",
                "payment_intent_id": str(payment_intent.id),
                "amount_charged": f"{total_amount / 100:.2f} {price_obj.currency.upper()}"
            }
        )
        
    except stripe.error.StripeError as se:
        raise HTTPException(status_code=400, detail=f"Stripe Error: {str(se)}")