# Octavera architecture (Milestone 1)

Plan references: docs/MASTER_SPEC_EN.md sec. 2-12, docs/PLAN_AR.md.

## Components

    Flutter app (app/)  --HTTP-->  FastAPI backend (backend/)  -->  providers
                                          |
                                    PostgreSQL (db/, Milestone 2 wiring)

### Flutter app
- Screens: Dashboard, Idea scoring report, AI Managers, design gallery.
  Bottom nav Home/Ideas/Managers/Builds/Apps; Settings, Providers, Logs in the
  drawer. 15-screen map in docs/DESIGN_SPEC.md; unbuilt screens are honest
  placeholders.
- AR/EN with full RTL; Arabic-Indic numerals in Arabic; bundled OFL fonts.
- lib/data/scoring.dart is a line-by-line Dart port of the backend scoring so
  displayed sample scores are computed by code, never hardcoded (plan sec. 5).

### Backend
- `octavera/scoring.py`: deterministic scoring. 8 criteria, weights
  15/15/15/15/10/10/10/10 (plan sec. 5). Combined rating = median of the
  managers' 0-10 ratings; points = rating/10 x weight; overall = Python round
  of the sum. Bands 85/70/50 (reused from Council, open point). Evidence
  Confidence 0-100: verified evidence needs URL + excerpt + retrieval date <=
  30 days; freshness 7 days; multi-domain corroboration bonus; weighted by
  criterion weights (own formula, open point). Veto reasons: illegal,
  requires_paid_service, serious_security_flaw, critical_requirement_failed.
  Owner ruling Dec 4: sensitive permissions alone never veto (non-strict).
- `octavera/managers.py`: the 8 roles (plan sec. 3), EN/AR names.
- `octavera/providers/`: ProviderRouter with fallback, retries, timeouts,
  quotas. Gemini (free tier) and Ollama (local) adapters with injectable
  transports. OutboundGuard rejects emails, phones, URLs, secret-like strings,
  paths and blocked terms before anything leaves: unpaid Gemini quota lets
  Google use submitted content, so only guarded generic idea text may go out.
- `octavera/api.py`: /health, /api/v1/criteria, /api/v1/managers,
  POST /api/v1/score. No auth, no DB in Milestone 1 (documented).

### Database
- db/migrations/0001_init.sql: 17 tables (the plan's 16 plus idea_vetoes),
  enums, app_uid() RLS helper, triggers, indexes, RLS policies on
  ideas/projects. db/tests/validate_static.py parses with pglast (the real
  PostgreSQL parser) and checks the 16 required tables; CI applies the
  migration on a real Postgres 16 service.

## Data flow for scoring (live mode, once the key exists)

1. App posts idea text to /api/v1/score.
2. Each of the 7 rating managers gets a structured prompt; Gemini returns
   per-criterion ratings (0-10) and evidence records. The CEO does not rate.
3. OutboundGuard screens every outbound prompt; ProviderRouter enforces quota
   and retries, falling back to Ollama.
4. scoring.py computes points, overall, band, evidence confidence and veto in
   deterministic code. The AI never produces the final number (plan sec. 5).

## Security notes
- No secrets in the repo; the Gemini key is an environment variable, held in
  the owner's vault (plan sec. 14).
- API keys never reach the Flutter client or generated projects (plan sec. 7).
