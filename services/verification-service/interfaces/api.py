from fastapi import FastAPI
from medchain_shared.utils.middlewares import CorrelationIdMiddleware

app = FastAPI(title="MedChain Verification Service")

app.add_middleware(CorrelationIdMiddleware)

@app.get("/health", tags=["System"])
async def health_check():
    return {"status": "healthy", "service": "verification-service"}