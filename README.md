# payment-agent-demo
Agentic Commerce demo with Stripe and Visa TAP (Trusted Agent Protocol)

## Agentic Commerce Flow
```text
[ AI Agent / MCP Server ] 
            │
            │ 1. "I want to buy SKU_123, here is my TAP Signature proof."
            ▼
 [ Merchant Storefront Gateway ]
            │
            │ 2. Validates the signature with agent's public key fetched from Visa agent registry.
            │ 3. Verifies that the item is in stock and the price is correct.
            ▼
     [ Stripe API ] 
            │
            │ 4. Storefront triggers stripe.PaymentIntent.create()
            ▼
 [ Customer's Bank Account ] <-- Funds are safely moved
```

## Integration Flow
```text
 ┌──────────────────────────────┐
 │    MERCHANT STOREFRONT       │
 └──────────────┬───────────────┘
                │
                │ 1. Publishes OpenAPI Spec / Documentation. 
                |    RFC 9421 does not specify the data schema of the CheckoutRequest. 
                |    Therefore, the Agent / MCP server must follow the merchant storefront's spec or signature validation will fail.
                ▼
 ┌──────────────────────────────┐
 │   AI AGENT COMPANY / WALLET  │
 ├──────────────────────────────┤
 │  • Reads the API Spec.       │
 │  • Configures MCP Tool parameters to match.
 │  • Signs payload using their private key.
 └──────────────────────────────┘
 ```

## Project Structure

```text
project-root/
├── .venv/                      <-- single, unified virtual environment
├── pyproject.toml              <-- Holds all dependencies for both the MCP server and Store gateway
├── uv.lock
├── payment-mcp/
│   ├── create_tap_sig.py
|   ├── generate_test_keys.py
│   └── main.py
└── storefront-gateway/
    ├── mock_visa_directory.py
    └── server.py
```


### Add MCP Server to Claude desktop confi
```
"mcpServers": {
    "agent-stripe-checkout": {
      "command": "uv", 
      "args": [
        "run",
        "--directory",
        "/Users/<your_user>/<path_you_cloned_to>/payment-agent-demo/payment_mcp",
        "main.py"
      ],
      "env": {
        "DEMO_AGENT_WALLET_ID": "mock_visa_tap_agent_01"
      }
    },
}
```

### Run Storefront Gateway Server
`uvicorn server:app --reload`
