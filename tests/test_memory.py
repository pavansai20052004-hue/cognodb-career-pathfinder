from app.memory import MemoryGraph


def test_overview_has_connected_graph() -> None:
    graph = MemoryGraph()
    overview = graph.overview()
    assert overview["nodes"] >= 30
    assert overview["relationships"] > overview["nodes"]


def test_role_detail_includes_requirements_and_courses() -> None:
    detail = MemoryGraph().role_detail("graph-app-engineer")
    assert detail is not None
    assert {item["name"] for item in detail["requirements"]} >= {"Cypher", "Graph Modeling"}
    assert any(item["name"] == "Graphs in Practice" for item in detail["courses"])


def test_career_path_finds_missing_skills_and_multihop_roles() -> None:
    result = MemoryGraph().career_path(["Python", "REST APIs"], "graph-app-engineer")
    assert result is not None
    assert 0 < result["progress"] < 100
    assert "Graph Modeling" in {item["skill"] for item in result["gaps"]}
    assert result["recommendations"]
    assert all(item["hops"] >= 2 for item in result["recommendations"])


def test_explore_has_typed_relationships() -> None:
    graph = MemoryGraph().explore("ai-engineer")
    assert graph is not None
    assert {edge["type"] for edge in graph["edges"]} == {"REQUIRES", "TEACHES", "BUILDS"}
