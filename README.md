# Octavera

AI app factory: eight specialized AI managers research, score and approve app
ideas, then generate, test and build real Flutter apps. Arabic and English UI.
Milestone 1 of 7 (see docs/PLAN_AR.md and docs/MASTER_SPEC_EN.md).

## Repository layout

- `app/` - Flutter interface (Dart). Dark "Mission Control" design, copper
  accent, AR/EN with full RTL. Screens run on sample data clearly labelled
  SAMPLE DATA until the backend is connected.
- `backend/` - FastAPI backend: deterministic scoring engine, manager layer,
  provider abstraction (Gemini free tier + local Ollama fallback) with an
  outbound guard that blocks personal data, secrets and URLs from leaving.
- `db/` - PostgreSQL schema (17 tables, RLS) as plain SQL migrations plus a
  static validator.
- `docs/` - architecture, API spec, design spec.
- `.github/workflows/` - CI: backend tests, database migration check on real
  Postgres, Flutter analyze/test/APK+AAB build.

## Setup

Backend (Python 3.12+):

    cd backend
    pip install -r requirements-dev.txt
    python -m pytest            # 46 tests
    uvicorn octavera.api:app --reload

App (Flutter stable):

    cd app
    flutter create --platforms=android .   # generate the Android scaffold
    flutter pub get
    flutter analyze --no-fatal-infos
    flutter test
    flutter build apk --release

Database: needs PostgreSQL 16. Apply `db/migrations/0001_init.sql` with psql,
then validate statically with `python db/tests/validate_static.py`. CI runs the
migration against a real Postgres service container.

Environment: copy `backend/.env.example`; see comments there. No secrets in
this repository, ever.

## Known limitations (Milestone 1)

- Live AI calls are built but need the owner's Gemini API key (free tier) on
  the host; without it everything runs offline on fixtures. Tests never touch
  the network.
- The API has no auth or database wiring yet (Milestone 2).
- Screens 2, 6-15 of the plan's 15-screen map are honest "not built yet"
  placeholders.
- Flutter 3.50 flags `package:flutter/material.dart` as deprecated in favor of
  `package:material_ui`, which is not on stable pub yet; analysis runs with
  `--no-fatal-infos` until it is.
- Design hex values are estimates from a reference JPEG; confirm on a real
  phone (docs/DESIGN_SPEC.md).
