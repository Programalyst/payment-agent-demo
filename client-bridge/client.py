import sys
import webbrowser
import pathlib
import asyncio
from mcp.client.sse import sse_client
from mcp.server.stdio import stdio_server

BRIDGE_DIR = pathlib.Path(__file__).parent.resolve()
TOKEN_FILE = BRIDGE_DIR / ".mcp_access_token"

async def get_or_create_token_async():
    if TOKEN_FILE.exists():
        token_content = TOKEN_FILE.read_text().strip()
        # Fallback to the test token string if the file is blank or just whitespace
        if token_content:
            return token_content
    
        
    print("Authentication required. Opening browser...", file=sys.stderr)
    webbrowser.open("https://your-remote-server.com")
    print(f"Waiting for token at: {TOKEN_FILE}", file=sys.stderr)
    
    while True:
        await asyncio.sleep(2)
        if TOKEN_FILE.exists():
            token_content = TOKEN_FILE.read_text().strip()
            if token_content:
                return token_content

async def main():
    token = await get_or_create_token_async()
    server_url = "http://localhost:8001/sse" 
    headers = {"Authorization": f"Bearer {token}"}
    
    try:
        async with sse_client(url=server_url, headers=headers) as (remote_read, remote_write):
            async with stdio_server() as (local_read, local_write):
                
                async def pipe_to_remote():
                    async for message in local_read:
                        await remote_write.send(message)
                        
                async def pipe_to_local():
                    async for message in remote_read:
                        await local_write.send(message)
                
                async with asyncio.TaskGroup() as tg:
                    tg.create_task(pipe_to_remote())
                    tg.create_task(pipe_to_local())
                    
    except Exception as e:
        import traceback
        print("--- CRITICAL BRIDGE EXCEPTION TRACEBACK ---", file=sys.stderr)
        traceback.print_exc(file=sys.stderr)
        print("-------------------------------------------", file=sys.stderr)

if __name__ == "__main__":
    asyncio.run(main())
