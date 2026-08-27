from fastapi.testclient import TestClient

from app.config import get_settings
from app.main import app
from app.service import get_graph


def setup_module() -> None:
    get_settings.cache_clear()
    get_graph.cache_clear()


client = TestClient(app)


def test_health_uses_safe_demo_without_credentials() -> None:
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {
        "ok": True,
        "mode": "demo",
        "message": "Interactive demo dataset is active.",
    }


def test_roles_and_graph_endpoints() -> None:
    roles = client.get("/api/roles")
    assert roles.status_code == 200
    slug = roles.json()[0]["slug"]
    assert client.get(f"/api/roles/{slug}").status_code == 200
    graph = client.get("/api/explore", params={"role": slug})
    assert graph.status_code == 200
    assert graph.json()["nodes"]


def test_path_payload_and_not_found_states() -> None:
    response = client.post(
        "/api/path",
        json={"skills": ["Python", "Python", "  REST APIs "], "target_role": "ai-engineer"},
    )
    assert response.status_code == 200
    assert response.json()["target"] == "AI Engineer"
    assert client.get("/api/roles/not-a-role").status_code == 404
    assert client.post("/api/path", json={"skills": [], "target_role": "missing"}).status_code == 404
