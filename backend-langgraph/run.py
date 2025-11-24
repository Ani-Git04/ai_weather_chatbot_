"""Run script for the backend."""
import os
import uvicorn
from app.config import settings

if __name__ == "__main__":
    # Cloud Run provides PORT env var, use it if available
    port = int(os.environ.get("PORT", settings.PORT))
    host = os.environ.get("HOST", settings.HOST)
    
    uvicorn.run(
        "app.main:app",
        host=host,
        port=port,
        reload=settings.ENVIRONMENT == "development",
        log_level="info"
    )




