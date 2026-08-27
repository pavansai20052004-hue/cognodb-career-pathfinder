# Pathfinder — Career Graph Explorer

[![CI](https://github.com/pavansai20052004-hue/cognodb-career-pathfinder/actions/workflows/ci.yml/badge.svg)](https://github.com/pavansai20052004-hue/cognodb-career-pathfinder/actions/workflows/ci.yml)
[![Python 3.11+](https://img.shields.io/badge/python-3.11%2B-3776AB)](https://www.python.org/)
[![CognoDB](https://img.shields.io/badge/database-CognoDB-d8ff4f)](https://cognodb.com/)

**Pathfinder** is a graph-powered career explorer. A visitor chooses the skills they already have and a role they want, then gets a practical learning roadmap connecting missing skills to courses and portfolio projects. The interactive explorer exposes the underlying role → skill ← course/project network.

> **Live demo:** [https://pathfinder-career-graph.onrender.com](https://pathfinder-career-graph.onrender.com)

## Product walkthrough

![Pathfinder homepage](docs/screenshots/home.png)

| Personalized multi-hop roadmap | Interactive relationship explorer |
|---|---|
| ![Generated roadmap](docs/screenshots/roadmap.png) | ![Career graph](docs/screenshots/graph.png) |

Short screen recording: [`docs/pathfinder-walkthrough.mp4`](docs/pathfinder-walkthrough.mp4)

## Why a graph database?

Career planning is made of many-to-many, changing relationships: skills unlock several roles; roles share skills; courses teach multiple skills; and projects prove combinations of them. The useful questions are paths, not rows:

- Which missing skills connect this person to a target role?
- Which course covers the most important gaps?
- Which adjacent role is reachable through skills the person already has?
- What resources sit two or more hops away from the current profile?

A relational version requires repeated joins across link tables and recursive logic that grows harder to reason about with each new entity. CognoDB stores the domain in its natural shape and expresses discovery as bounded traversals. Adding a new relationship type expands what the product can discover without redesigning a join-heavy query layer.

## Data model

```mermaid
erDiagram
    ROLE ||--o{ SKILL : "REQUIRES {level}"
    COURSE }o--o{ SKILL : TEACHES
    PROJECT }o--o{ SKILL : BUILDS
    ROLE }o--o{ ROLE : ADJACENT_TO

    ROLE {
      string slug UK
      string name
      string summary
      integer demand
      string salary
    }
    SKILL {
      string slug UK
      string name
      string category
    }
    COURSE {
      string slug UK
      string name
      string provider
      string duration
      float rating
    }
    PROJECT {
      string slug UK
      string name
      string difficulty
    }
```

The bundled realistic seed contains 35 nodes and 88 typed relationships. It is intentionally small for the c0 free tier and easy to inspect during an interview.

## Main graph queries

All application queries live in [`app/queries.py`](app/queries.py) and use Neo4j driver parameters.

### Skill-gap roadmap

The target role fans out to every required skill, excludes skills the person already supplied, then walks back from each missing skill to matching courses and projects.

```cypher
MATCH (target:Role {slug: $target_role})-[req:REQUIRES]->(missing:Skill)
WHERE NOT missing.name IN $skills
OPTIONAL MATCH (course:Course)-[:TEACHES]->(missing)
OPTIONAL MATCH (project:Project)-[:BUILDS]->(missing)
RETURN target.name, missing.name, req.level, course, project
```

### Awkward-in-SQL multi-hop discovery

This traversal starts from known skills, finds roles requiring them, crosses to adjacent roles, and discovers the still-missing skills for those next opportunities. It crosses four relationships and is the kind of evolving recursive question a graph handles cleanly.

```cypher
MATCH (known:Skill)
WHERE known.name IN $skills
MATCH path=(known)<-[:REQUIRES]-(bridge:Role)-[:ADJACENT_TO]->(next:Role)
MATCH (next)-[:REQUIRES]->(needed:Skill)
WHERE NOT needed.name IN $skills
RETURN next.name, collect(DISTINCT needed.name), min(length(path))
```

## Run locally

Prerequisites: Python 3.11+ and, for live mode, a CognoDB Cloud c0 instance.

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env
uvicorn app.main:app --reload
```

Without credentials, the app starts with its clearly labeled local demo graph. Open <http://127.0.0.1:8000>.

## Create and seed CognoDB Cloud

1. Create an account at [console.cognodb.com/signup](https://console.cognodb.com/signup).
2. Create a free **c0** instance and copy the password when it is shown.
3. Copy `.env.example` to `.env` and set:

   ```dotenv
   COGNODB_URI=bolt+s://your-instance-id.databases.cognodb.cloud
   COGNODB_USERNAME=cognodb
   COGNODB_PASSWORD=your-one-time-password
   COGNODB_DATABASE=neo4j
   ```

4. Load the bundled graph and start the app:

   ```bash
   python scripts/seed.py
   uvicorn app.main:app --reload
   ```

The seed script creates four uniqueness constraints and uses `MERGE`, so it is safe to run again. It never deletes unrelated data.

## API

| Endpoint | Purpose |
|---|---|
| `GET /api/health` | Connectivity and active data mode |
| `GET /api/overview` | Graph counts for the home page |
| `GET /api/roles` | Role cards and requirements |
| `GET /api/roles/{slug}` | One role, skills and learning resources |
| `POST /api/path` | Parameterized skill-gap and multi-hop roadmap |
| `GET /api/explore?role={slug}` | Bounded graph for the D3 explorer |
| `GET /docs` | Generated OpenAPI explorer |

## Quality checks

```bash
ruff check .
ruff format --check .
pytest -q
python scripts/verify_no_secrets.py
```

The test suite covers the API contract, validation and not-found states, graph counts, role/resource resolution, multi-hop recommendations and typed graph output. CI runs on every push and pull request.

## Deployment

The included `Dockerfile` and `render.yaml` deploy the service to Render or any OCI-compatible host.

1. Create a web service from this repository.
2. Select the Docker runtime (Render detects `render.yaml`).
3. Add `COGNODB_URI`, `COGNODB_USERNAME`, `COGNODB_PASSWORD`, and `COGNODB_DATABASE` as private environment variables.
4. Keep `ALLOW_DEMO_FALLBACK=true` if evaluators should still see the product during a temporary database pause.
5. Use `/api/health` as the health check.

See [`docs/ARCHITECTURE.md`](docs/ARCHITECTURE.md) for system boundaries, failure behavior and security decisions.

## Project structure

```text
app/
  main.py          HTTP routes, validation and error handling
  database.py      Official Neo4j driver / CognoDB adapter
  queries.py       Centralized parameterized Cypher
  memory.py        Explicit local and outage-safe demo adapter
  static/          Responsive interface and D3 graph explorer
data/
  career_graph.json  Realistic, reviewable seed graph
scripts/
  seed.py          Idempotent CognoDB loader
  verify_no_secrets.py
tests/             API and graph behavior tests
docs/              Architecture, screenshots and walkthrough video
```

## Design and engineering notes

- The interface has intentional loading, empty, result and error states.
- The UI is responsive, keyboard-accessible and respects reduced-motion preferences.
- The browser never sees database credentials or arbitrary query access.
- Database failures are logged server-side and surfaced as a safe message; a visible badge identifies fallback mode.
- The API/data boundary makes it straightforward to add authentication or a saved user profile later.

Built by **Pavan Sai** for Wexa AI’s CognoDB Assignment 2.

