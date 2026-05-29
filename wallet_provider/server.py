from fastapi import FastAPI, HTTPException, status, Request
from mcp.server.fastmcp import FastMCP
from stripe_tools import register_stripe_tools

# 1. Initialize FastMCP with stateless_http enabled
mcp = FastMCP("Stripe Checkout Agent Demo", stateless_http=True)
register_stripe_tools(mcp)

app = FastAPI()

# 2. Add an HTTP intercept middleware layer to verify the token
@app.middleware("http")
async def verify_mcp_token(request: Request, call_next):
    # Only enforce token security on MCP streaming paths
    if request.url.path in ["/sse", "/messages"]:
        auth_header = request.headers.get("Authorization")
        
        if not auth_header or not auth_header.startswith("Bearer "):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing or invalid token structure"
            )
        
        # Extract the key text string out of the header split array
        token_parts = auth_header.split(" ")
        if len(token_parts) != 2:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token header format"
            )

        token = token_parts[1] # Get the token value after 'Bearer'

        if token != "valid_secret_user_token":
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid token"
            )
            
    # Proceed to pass the traffic forward to the internal FastMCP app layer
    return await call_next(request)

# 3. Mount FastMCP at the root path cleanly without conflicting parameters
# this allows us to run the MCP server within FastAPI server
app.mount("/", mcp.sse_app())

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8001)