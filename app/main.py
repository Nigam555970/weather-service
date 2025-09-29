from fastapi import FastAPI
from contextlib import asynccontextmanager
from .db import create_db_table
from .api import router as api_router

# Database file path
DB_FILE = "weather_data.db"

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown logic using lifespan."""
    create_db_table(DB_FILE)  # run once at startup
    yield
    # optional shutdown logic here

app = FastAPI(
    title="Weather Reporting Service",
    description="API to fetch weather data, store it, and generate reports.",
    lifespan=lifespan
)

# Include API routes
app.include_router(api_router, prefix="/api")

@app.get("/")
def read_root():
    return {
        "message": "Welcome to the Weather Reporting Service. "
                   "Use /api/weather-report or /api/export/excel"
    }
