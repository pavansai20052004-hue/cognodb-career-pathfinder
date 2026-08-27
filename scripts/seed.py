"""Load the realistic demo career graph into CognoDB Cloud.

Run from the repository root after setting COGNODB_URI and COGNODB_PASSWORD.
The script is idempotent: it uses MERGE for nodes and relationships.
"""

import json
import os
from pathlib import Path

from neo4j import GraphDatabase

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "career_graph.json"


def require_env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if not value:
        raise SystemExit(f"Missing required environment variable: {name}")
    return value


def main() -> None:
    uri = require_env("COGNODB_URI")
    username = require_env("COGNODB_USERNAME", "cognodb")
    password = require_env("COGNODB_PASSWORD")
    database = require_env("COGNODB_DATABASE", "neo4j")
    data = json.loads(DATA_PATH.read_text(encoding="utf-8"))

    driver = GraphDatabase.driver(uri, auth=(username, password))
    try:
        driver.verify_connectivity()
        with driver.session(database=database) as session:
            for statement in (
                "CREATE CONSTRAINT skill_slug IF NOT EXISTS FOR (n:Skill) REQUIRE n.slug IS UNIQUE",
                "CREATE CONSTRAINT role_slug IF NOT EXISTS FOR (n:Role) REQUIRE n.slug IS UNIQUE",
                "CREATE CONSTRAINT course_slug IF NOT EXISTS FOR (n:Course) REQUIRE n.slug IS UNIQUE",
                "CREATE CONSTRAINT project_slug IF NOT EXISTS FOR (n:Project) REQUIRE n.slug IS UNIQUE",
            ):
                session.run(statement).consume()

            session.run(
                "UNWIND $rows AS row MERGE (n:Skill {slug: row.slug}) SET n += row",
                rows=data["skills"],
            ).consume()
            session.run(
                """UNWIND $rows AS row
                MERGE (n:Role {slug: row.slug})
                SET n.name = row.name, n.summary = row.summary,
                    n.demand = row.demand, n.salary = row.salary""",
                rows=data["roles"],
            ).consume()
            session.run(
                """UNWIND $rows AS row
                MERGE (n:Course {slug: row.slug})
                SET n.name = row.name, n.provider = row.provider,
                    n.duration = row.duration, n.rating = row.rating""",
                rows=data["courses"],
            ).consume()
            session.run(
                """UNWIND $rows AS row
                MERGE (n:Project {slug: row.slug})
                SET n.name = row.name, n.difficulty = row.difficulty""",
                rows=data["projects"],
            ).consume()

            role_requirements = [{"role": role["slug"], **item} for role in data["roles"] for item in role["requires"]]
            session.run(
                """UNWIND $rows AS row
                MATCH (role:Role {slug: row.role}), (skill:Skill {slug: row.skill})
                MERGE (role)-[rel:REQUIRES]->(skill)
                SET rel.level = row.level""",
                rows=role_requirements,
            ).consume()

            adjacencies = [
                {"source": role["slug"], "target": target}
                for role in data["roles"]
                for target in role.get("adjacent_to", [])
            ]
            session.run(
                """UNWIND $rows AS row
                MATCH (source:Role {slug: row.source}), (target:Role {slug: row.target})
                MERGE (source)-[:ADJACENT_TO]->(target)""",
                rows=adjacencies,
            ).consume()

            course_skills = [
                {"course": course["slug"], "skill": skill} for course in data["courses"] for skill in course["teaches"]
            ]
            session.run(
                """UNWIND $rows AS row
                MATCH (course:Course {slug: row.course}), (skill:Skill {slug: row.skill})
                MERGE (course)-[:TEACHES]->(skill)""",
                rows=course_skills,
            ).consume()

            project_skills = [
                {"project": project["slug"], "skill": skill}
                for project in data["projects"]
                for skill in project["builds"]
            ]
            session.run(
                """UNWIND $rows AS row
                MATCH (project:Project {slug: row.project}), (skill:Skill {slug: row.skill})
                MERGE (project)-[:BUILDS]->(skill)""",
                rows=project_skills,
            ).consume()

        print("Seed complete: career graph is ready.")
    finally:
        driver.close()


if __name__ == "__main__":
    main()
