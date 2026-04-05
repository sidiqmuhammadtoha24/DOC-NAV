from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import APP_NAME, DEBUG
from app.database import init_db
from app.api.routes import router
from app.api.chat import router as chat_router

# Initialize FastAPI app
app = FastAPI(
    title=APP_NAME,
    description="GRC Document Navigator - Easily find and manage compliance documents",
    version="1.0.0",
    debug=DEBUG
)

# CORS middleware for frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000", "http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include API routes
app.include_router(router, prefix="/api")
app.include_router(chat_router, prefix="/api")


@app.on_event("startup")
def on_startup():
    """Initialize database on startup"""
    init_db()
    print(f"{APP_NAME} started!")


@app.get("/")
def root():
    return {
        "app": APP_NAME,
        "status": "running",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"status": "healthy"}
