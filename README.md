# Octavera

An AI app factory. Eight AI "managers" research, score and approve app ideas,
then the backend generates, tests and builds a real Flutter Android app through
GitHub Actions. Arabic and English UI. Free tools only: no paid APIs, no cards.

> Status: early and working, not polished. Everything below was built and run
> in CI. Nothing here has been verified on a large range of phones. See
> "Known limitations".

## Screenshots

These are **test renders**, not phone screenshots. They are produced by the
app's own widget tests with fixture data (some screens say SAMPLE DATA or saved
run on purpose), so they show layout and Arabic/English RTL, not live results.

| | English | Arabic |
|---|---|---|
| Ideas | ![Ideas](docs/img/ideas_en.png) | ![Ideas](docs/img/ideas_ar.png) |
| Score detail | ![Score](docs/img/score_en.png) | ![Score](docs/img/score_ar.png) |
| Builds | ![Builds](docs/img/builds_live_done_en.png) | ![Builds](docs/img/builds_live_done_ar.png) |
| Apps and downloads | ![Apps](docs/img/apps_downloads_en.png) | ![Apps](docs/img/apps_downloads_ar.png) |
| Providers | ![Providers](docs/img/providers_en.png) | ![Providers](docs/img/providers_ar.png) |

## Get the app

Download the APK from the latest [Release](../../releases). It is signed with a
fixed debug key: fine for trying it, not for the Play Store. Android only.

## How it works

1. Discovery: one manager proposes ideas, code looks up public evidence
   (GitHub, pub.dev, npm, Stack Overflow), the managers score each idea.
2. A deterministic scoring engine turns manager ratings into the final score.
   The AI never sets the score directly.
3. Approved ideas can be built: the backend asks a model for the code, a GitHub
   Actions workflow tests and builds it, and the app links the APK.
4. An outbound guard blocks personal data, secrets and URLs from going to model
   providers. Only generic idea text is sent.

## Repository layout

- `app/` - Flutter interface (Dart). Dark "Mission Control" design, copper
  accent, AR/EN with full RTL. Dashboard, Managers, Builds and Apps read the
  backend.
- `backend/` - FastAPI backend: deterministic scoring engine, manager layer,
  provider chain (Gemini, Groq, Cloudflare, OpenRouter, NVIDIA, Ollama) with an
  outbound guard that blocks personal data, secrets and URLs from leaving, and
  a durable store (SQLite, or Cloudflare D1 on the host).
- `db/` - PostgreSQL schema (17 tables, RLS) as plain SQL migrations plus a
  static validator. Planned shape only: the backend does not use it yet.
- `docs/` - architecture, API spec, design spec, screenshots.
- `.github/workflows/` - CI: backend tests, database migration check on real
  Postgres, Flutter analyze/test/APK+AAB build.

## Setup

Backend (Python 3.12+):

    cd backend
    pip install -r requirements-dev.txt
    python -m pytest            # about 230 tests, none touch the network
    uvicorn octavera.api:app --reload

App (Flutter stable):

    cd app
    flutter create --platforms=android .   # generate the Android scaffold
    flutter pub get
    flutter analyze --no-fatal-infos
    flutter test
    flutter build apk --release

Storage: the backend needs no database server. It writes SQLite under
OCTAVERA_DATA_DIR (default `data/`), or Cloudflare D1 when CF_D1_ACCOUNT_ID,
CF_D1_DATABASE_ID and CF_D1_TOKEN are set. The Postgres schema in `db/` is a
plan: validate it with `python db/tests/validate_static.py`; CI applies it to a
real Postgres service container, but nothing at runtime uses it.

Environment: copy `backend/.env.example`; see comments there. No secrets in
this repository, ever.

## Known limitations (Dec 6, 2026)

- Live AI needs provider keys on the host. Without any, endpoints answer 503
  instead of making up results. Tests never touch the network.
- Free-tier providers change daily. Check /api/v1/providers/registry and
  /api/v1/providers/usage; only OpenRouter free has a verified daily limit in
  the code (50 requests). Others are counted but not stopped unless DAILY_LIMITS is set.
- Gemini's unpaid tier may use submitted content to improve Google's products;
  only generic idea text is sent.
- The Stack Overflow evidence source currently answers HTTP 400 when called from the free Render host (works elsewhere); research then uses the other sources.
- Render's free disk is wiped on redeploy; the durable store (D1) is what survives.
- Dart code compiles only in CI here. Nothing is verified on a real phone or emulator.
- The access key gate (OCTAVERA_API_KEY) is off.
- Flutter flags `package:flutter/material.dart` as deprecated in favor of
  `package:material_ui`, which is not on stable pub yet; analysis runs with
  `--no-fatal-infos` until it is.
- Design hex values are estimates from a reference JPEG; confirm on a real
  phone (docs/DESIGN_SPEC.md).

## Credits

Built with the help of Instinct, an AI assistant.

بُني بمساعدة Instinct، مساعد ذكاء اصطناعي.

## License

MIT, see [LICENSE](LICENSE). Bundled fonts are under the SIL Open Font License,
see [NOTICE](NOTICE).
