# Octavera API (Milestone 1)

Base: `/api/v1`. JSON only. No authentication in Milestone 1 (Milestone 2 adds
auth and ownership checks, plan sec. 11).

## GET /health
Liveness probe. `200 {"status": "ok"}`.

## GET /api/v1/criteria
The 8 scoring criteria with weights (sum 100).

## GET /api/v1/managers
The 8 AI manager roles with EN/AR names and responsibilities.

## POST /api/v1/score
Request:

    {
      "manager_ratings": {"<manager_key>": {"<criterion_key>": 0-10, ...}, ...},
      "evidence": [{"criterion": "...", "kind": "verified|assumption",
                    "source_domain": "...", "url": "...",
                    "retrieved_on": "YYYY-MM-DD", "excerpt": "..."}],
      "veto_reasons": ["illegal", ...]
    }

Response: per-criterion points, overall (0-100), band
(exceptional/strong/good/postpone/vetoed), evidence confidence (0-100),
strengths/weaknesses (the two highest and lowest relative criteria), veto
reasons, band explanation EN/AR, and the list of valid veto reason options.

Errors: 422 on unknown criteria, out-of-range ratings or unknown veto reasons.
