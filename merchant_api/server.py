from fastapi import FastAPI

from routers.checkout import router as checkout_router

app = FastAPI(title="Production-Grade Storefront Gateway (Visa TAP Integrated)")

app.include_router(checkout_router, prefix="/api/v1")

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)