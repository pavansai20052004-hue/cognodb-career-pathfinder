import logging
from functools import lru_cache

from app.config import get_settings
from app.database import CognoGraph
from app.memory import MemoryGraph

logger = logging.getLogger(__name__)


@lru_cache
def get_graph():
    settings = get_settings()
    if settings.demo_mode or not settings.has_database_credentials:
        return MemoryGraph()
    graph = CognoGraph(settings)
    try:
        graph.health()
        return graph
    except Exception:
        graph.close()
        if not settings.allow_demo_fallback:
            raise
        logger.exception("CognoDB is unreachable; switching to the demo dataset")
        return MemoryGraph()
