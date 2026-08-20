from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, Response
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from .renderer import MermaidRenderer

STATIC_DIR = Path(__file__).resolve().parent.parent / "static"

renderer = MermaidRenderer(scale=2)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await renderer.start()
    yield
    await renderer.stop()


app = FastAPI(title="mermaid-png", lifespan=lifespan)


MEDIA_TYPES = {"png": "image/png", "svg": "image/svg+xml"}


class RenderRequest(BaseModel):
    code: str
    padding: int = Field(default=16, ge=0, le=200)
    format: Literal["png", "svg"] = "png"


@app.post("/api/render")
async def render(req: RenderRequest):
    if not req.code.strip():
        return JSONResponse({"error": "Nothing to render"}, status_code=400)
    try:
        image = await renderer.render(req.code, req.padding, req.format)
    except ValueError as exc:
        return JSONResponse({"error": str(exc)}, status_code=400)
    return Response(content=image, media_type=MEDIA_TYPES[req.format])


@app.get("/")
async def index():
    return FileResponse(STATIC_DIR / "index.html")


app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")
