import logging
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException, Query, Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.models import SkillInput
from app.service import get_graph

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")

BASE_DIR = Path(__file__).resolve().parent
app = FastAPI(title="Pathfinder Career Graph", version="1.0.0")
app.mount("/static", StaticFiles(directory=BASE_DIR / "static"), name="static")


@app.exception_handler(Exception)
async def unexpected_error(_: Request, exc: Exception) -> JSONResponse:
    logging.getLogger(__name__).exception("Unhandled application error", exc_info=exc)
    return JSONResponse(
        status_code=503,
        content={"detail": "The graph service is temporarily unavailable. Please try again shortly."},
    )


@app.get("/", include_in_schema=False)
def index() -> FileResponse:
    return FileResponse(BASE_DIR / "static" / "index.html")


@app.get("/api/health")
def health(graph=Depends(get_graph)) -> dict:
    return graph.health()


@app.get("/api/overview")
def overview(graph=Depends(get_graph)) -> dict:
    return graph.overview()


@app.get("/api/roles")
def roles(graph=Depends(get_graph)) -> list[dict]:
    return graph.list_roles()


@app.get("/api/roles/{slug}")
def role(slug: str, graph=Depends(get_graph)) -> dict:
    result = graph.role_detail(slug)
    if not result:
        raise HTTPException(status_code=404, detail="Role not found")
    return result


@app.post("/api/path")
def pathfinder(payload: SkillInput, graph=Depends(get_graph)) -> dict:
    result = graph.career_path(payload.skills, payload.target_role)
    if not result:
        raise HTTPException(status_code=404, detail="Target role not found")
    return result


@app.get("/api/explore")
def explore(role: str = Query(min_length=1), graph=Depends(get_graph)) -> dict:
    result = graph.explore(role)
    if not result:
        raise HTTPException(status_code=404, detail="No graph data found for this role")
    return result
