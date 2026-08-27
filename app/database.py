import logging
from typing import Any

from neo4j import GraphDatabase

from app import queries
from app.config import Settings

logger = logging.getLogger(__name__)


def _plain(value: Any) -> Any:
    if hasattr(value, "items"):
        return {key: _plain(item) for key, item in value.items()}
    if isinstance(value, list):
        return [_plain(item) for item in value]
    return value


class CognoGraph:
    mode = "cognodb"

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.driver = GraphDatabase.driver(
            settings.cognodb_uri,
            auth=(settings.cognodb_username, settings.cognodb_password),
            connection_timeout=5,
            max_connection_pool_size=25,
        )

    def close(self) -> None:
        self.driver.close()

    def _run(self, query: str, parameters: dict | None = None) -> list[dict]:
        with self.driver.session(database=self.settings.cognodb_database) as session:
            return [_plain(record.data()) for record in session.run(query, parameters or {})]

    def health(self) -> dict:
        self.driver.verify_connectivity()
        return {"ok": True, "mode": self.mode, "message": "Connected to CognoDB Cloud."}

    def overview(self) -> dict:
        row = self._run(queries.OVERVIEW)[0]
        row.update({"mode": self.mode})
        return row

    def list_roles(self) -> list[dict]:
        return self._run(queries.LIST_ROLES)

    def role_detail(self, slug: str) -> dict | None:
        rows = self._run(queries.ROLE_DETAIL, {"slug": slug})
        return rows[0] if rows else None

    def career_path(self, skills: list[str], target_role: str) -> dict | None:
        rows = self._run(queries.CAREER_PATH, {"skills": skills, "target_role": target_role})
        if not rows:
            return None
        path = rows[0]
        recommendations = self._run(
            queries.MULTI_HOP_RECOMMENDATIONS,
            {"skills": skills, "target_role": target_role},
        )
        detail = self.role_detail(target_role)
        total = len(detail["requirements"]) if detail else len(path["gaps"])
        path["progress"] = round(100 * (total - len(path["gaps"])) / total) if total else 0
        path["recommendations"] = recommendations
        path["target_slug"] = target_role
        return path

    def explore(self, slug: str) -> dict | None:
        rows = self._run(queries.EXPLORE_GRAPH, {"slug": slug})
        if not rows:
            return None
        nodes: dict[str, dict] = {}
        edges: set[tuple[str, str, str]] = set()
        for row in rows:
            for key, kind in (("role", "role"), ("skill", "skill"), ("course", "course"), ("project", "project")):
                item = row.get(key)
                if not item:
                    continue
                props = dict(item)
                slug_value = props.get("slug")
                node_id = f"{kind}:{slug_value}"
                nodes[node_id] = {"id": node_id, "label": props.get("name", slug_value), "kind": kind, "group": kind}
            role_id = f"role:{row['role']['slug']}"
            skill_id = f"skill:{row['skill']['slug']}"
            edges.add((role_id, skill_id, "REQUIRES"))
            if row.get("course"):
                edges.add((f"course:{row['course']['slug']}", skill_id, "TEACHES"))
            if row.get("project"):
                edges.add((f"project:{row['project']['slug']}", skill_id, "BUILDS"))
        return {
            "nodes": list(nodes.values()),
            "edges": [
                {"source": source, "target": target, "type": rel_type} for source, target, rel_type in sorted(edges)
            ],
        }
