# Architecture

Pathfinder is intentionally small enough to explain line by line. The browser is a static client, FastAPI is the boundary that validates inputs and shapes responses, and the official Neo4j Python driver communicates with CognoDB over encrypted Bolt.

```mermaid
flowchart LR
    U[Non-technical user] -->|HTTPS| UI[Responsive HTML/CSS/JS]
    UI -->|JSON API| API[FastAPI]
    API --> S[Graph service]
    S -->|Parameterized Cypher| N[Official Neo4j driver]
    N -->|Bolt + TLS| C[(CognoDB Cloud)]
    S -. database unavailable .-> M[(Read-only demo dataset)]
    D[career_graph.json] --> SEED[Idempotent seed script]
    SEED -->|MERGE + constraints| C
```

## Boundaries

- `app/main.py` owns HTTP concerns: routes, validation, status codes and a safe global error response.
- `app/database.py` owns driver sessions and turns records into plain JSON values.
- `app/queries.py` is the audit-friendly inventory of application Cypher. Every external value is a driver parameter.
- `app/memory.py` implements the same response contract for local evaluation and a graceful, clearly labeled fallback.
- `scripts/seed.py` is the only data-loading path. It creates uniqueness constraints and uses idempotent `MERGE` statements.
- `app/static/` is a dependency-light client. D3 renders the graph, while semantic HTML preserves keyboard and screen-reader access.

## Failure behavior

The service checks connectivity once when its graph dependency is created. If credentials are missing, local demo mode is selected. If configured CognoDB is unreachable and `ALLOW_DEMO_FALLBACK=true`, the app logs the connection exception and serves the deterministic demo graph with a visible “Demo graph” badge. If fallback is disabled, the API returns a generic 503 rather than exposing credentials or driver details.

## Security decisions

- Connection URI, username, password and database name are read from environment variables.
- `.env` is ignored and only `.env.example` is committed.
- The frontend never receives database credentials and cannot issue arbitrary Cypher.
- Query values are parameters; Cypher strings are constants.
- Seed operations are additive/idempotent and do not delete an existing database.

