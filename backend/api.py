from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
import sys
import os
from dotenv import load_dotenv

# Load env
load_dotenv()

# Add project root to path
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "../")))

from backend.db import get_dashboard_stats_cached, get_top_ips_cached, init_db

app = FastAPI(title="SENTINEL-IoT Threat Intel API")

# Enable CORS for public access (or at least from Dashboard)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize DB on start
init_db()

@app.get("/")
def read_root():
    return {"status": "active", "system": "SENTINEL-IoT"}

@app.get("/feed/ips")
def get_bad_ips():
    return get_top_ips_cached(limit=100)

@app.get("/dashboard/stats")
def get_dashboard_stats():
    try:
        return get_dashboard_stats_cached()
    except Exception as e:
        print(f"Error: {e}")
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST_IP", "0.0.0.0")
    port = int(os.getenv("API_PORT", 8000))
    uvicorn.run(app, host=host, port=port)
