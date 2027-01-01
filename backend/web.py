from pathlib import Path
from fastapi.staticfiles import StaticFiles

from .main import app

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "frontend" / "dist"

app.mount(
    "/",
    StaticFiles(directory=DIST, html=True),
    name="dashboard"
)
