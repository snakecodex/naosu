"""Naosu API entry point."""

from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from app import tickets

FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

app = FastAPI(title="Naosu", version="0.1.0")

app.include_router(tickets.router)

# API routers are included above this mount. The mount at "/" catches every other
# path, so it has to stay last.
app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
