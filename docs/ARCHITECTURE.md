# Octavera architecture (updated Dec 6, 2026)

Plan references: docs/MASTER_SPEC_EN.md sec. 2-12, docs/PLAN_AR.md.

## Components

    Flutter app (app/)  --HTTP-->  FastAPI backend (backend/)  -->  providers
                                          |
                          livestore.py: SQLite file, or Cloudflare D1 when
                          CF_D1_* is set (what the code really uses today)

The PostgreSQL schema in db/ is NOT wired to the backend. It is kept as the
planned shape and is only checked in CI. Nothing at runtime reads or writes it.

### Flutter app
- Screens: Dashboard, Ideas, AI Managers, Builds, Apps, Generate, Providers,
  Logs and a labeled design gallery (sample data on purpose). Bottom nav
  Home/Ideas/Managers/Builds/Apps; Settings, Providers, Logs in the drawer.
  15-screen map in docs/DESIGN_SPEC.md. Dashboard and Managers read the real
  backend (/stats, /runs/latest); with no data they say so.
- File names: source files carry their real names. (Earlier uploads added a
  number prefix; build-app.yml still strips such prefixes, which now does nothing.)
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
- `octavera/api.py`: scoring, live evaluation, discovery, builds, versions,
  and status endpoints (see docs/API_SPEC.md and the list below). The access
  key gate (OCTAVERA_API_KEY) exists and is OFF by default.
- `octavera/livestore.py`: durable store for ideas, rejected ideas, manager
  runs, build records and provider usage per day. SQLite locally, D1 on Render
  (Render's free disk is wiped on redeploy, so D1 is what survives).
- `octavera/registry.py`: providers, known models and a privacy line per
  provider with its source and check date ("unconfirmed" when not read).
- `octavera/usage.py`: per-provider daily counter with a stop before the limit.
- `octavera/bias.py`, `rubric.py`: skeptic round, criteria order per manager,
  bias checks, score definitions and a drift check. They guide and report; the
  score engine is unchanged.
- `octavera/repair.py`, `generator.py`: generated-app repair loop (stop rules,
  exact error back to the model) and the allowed-widget list and layout shapes.

Endpoints added since Milestone 1: /api/v1/score/live, /evaluate, /discover,
/research, /runs, /runs/latest, /ideas, /ideas/rejected, /stats,
/providers/registry, /providers/usage, /scoring/definitions, /builds (+ status,
latest, apk), /projects/{id}/versions.

### Database (planned schema, not wired)
- db/migrations/0001_init.sql: 17 tables (the plan's 16 plus idea_vetoes),
  enums, app_uid() RLS helper, triggers, indexes, RLS policies on
  ideas/projects. db/tests/validate_static.py parses with pglast (the real
  PostgreSQL parser) and checks the 16 required tables; CI applies the
  migration on a real Postgres 16 service.

## Data flow for scoring (live mode, once the key exists)

1. App posts idea text to /api/v1/evaluate (or /score/live).
2. A skeptic names fatal flaws first, seeing no rating. Each of the 7 rating
   managers then gets a structured prompt with score definitions and its own
   criteria order, and returns per-criterion ratings (0-10) and evidence
   records. The CEO does not rate.
3. OutboundGuard screens every outbound prompt; ProviderRouter follows the
   fallback chain (Gemini, Groq, Cloudflare, OpenRouter, NVIDIA, Ollama),
   skips a provider near its daily limit, and records every call.
4. scoring.py computes points, overall, band, evidence confidence and veto in
   deterministic code. The AI never produces the final number (plan sec. 5).

## Security notes
- No secrets in the repo.
- Bring your own key (Dec 6, 2026, supersedes the earlier host-keys design): the
  app stores the user's own provider keys on the device and sends them as
  request headers; `octavera/byok.py` builds the provider chain from those
  headers for one request and drops them. Host provider keys are ignored unless
  `OCTAVERA_SERVER_KEYS=1`. Keys are never logged, stored in runs or sent to
  workflows (workflow inputs are visible in logs). Start build is owner-only
  (403 unless `OCTAVERA_SERVER_KEYS=1`).
- Keys are not encrypted at rest on the device (SharedPreferences).
