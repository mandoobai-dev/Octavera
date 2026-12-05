# Octavera milestone notes (running)

Honest list of what is real, what is missing and what is untested. Updated after each milestone. Not pushed until approved.

## M1 Foundation (done)
- Real: FastAPI skeleton, scoring in code, 8 manager definitions, DB schema files.
- Flaws: no authentication; no database wiring in the API yet.

## M2 Managers and collaboration (built)
- Real: CEO coordinates and approves or rejects, 7 managers rate, score computed by code, non-strict veto.
- Flaws: Flutter screens for M2 and M3 are local only, not pushed.

## M3 Discovery and research (pushed, run)
- Real run: MicroHabit Loop 71/100, ContextNote Local 54/100, evidence confidence 34.
- Flaws: duplicate check is lexical, not semantic; evidence confidence is low; free quotas are tight (OpenRouter 50/day).

## M4 Planning and Flutter generation (pushed, run)
- Real: Gemini wrote plan and Dart code, analyze repair loop works.
- Flaws: generator failed twice on a bracket check (run 2 and 3); cause unproven (real model error or the old check miscounting). Fixed check and logging pushed, then passed in run 4.

## M5 Tests and APK (pushed, run)
- Real: APK built on GitHub Actions, 47.8 MB, 3 ABIs, debug-signed, analyze 0 errors, 4 tests passed. Installed on the user's phone and opened.
- Flaws: only 4 tests (1 smoke, 3 model round trips); no UI tests; debug signing key (not store-ready); no device test in CI; first run failed because my test-output parser did not know the GitHub format.

## M6 ZIP, downloads, versions (pushed, run 47417792039)
- Real: checked source ZIP (45 files), versions never overwritten, checksums, download endpoints.
- Flaws: ZIP contents checked only by the CI script, not opened by me; the private File page serves a ZIP of the APK (APK not allowed), download on the phone worked only for the APK path the user used; no hosted backend (files on disk only, no database table or UI for versions); no "request changes, new version" flow yet.

## Known flaws of the generated MicroHabit Loop (first app)
- Streak is a plain counter: no date check, never resets, repeat taps on one day add up.
- Habit stacks are saved but nothing uses them.
- Export and import are copy and paste text, not files.
- Light theme (plan said dark first).
- Never checked beyond the user opening it on his phone.

## Open items
- Push the M2/M3 Flutter app files (needs his file-list OK).
- Hosted backend gap: the app runs locally; no deployed API.
- Cleanup when he says he is finished: repo back to PUBLIC, delete the 5 repo secrets (he may rotate keys).

## M7 decisions log
- 10:45 PM: first proposal was 3 hand-written templates. User rejected it: Octavera must generate everything itself, games included, with the same pipeline. Any helper knowledge (prompts, rules, validators, test harness) must live inside Octavera, not be hand-built per app.
- Revised plan sent to the user for approval (plain Flutter canvas for games, category-aware planning and generation, generic validators, generic quality checks, one real run per category). Nothing built yet.

## M7 progress (22:55)
- Done locally, NOT pushed: knowledge.py (Flame 1.38.2 API rules), gamegen.py, planning category + game spec, generator branch. 136 pytest pass (10 new).
- Local Flutter check on a generated tree (fixture Dart standing in for AI output): analyze 0 errors, flutter test 9 tests pass after one real finding: float time sum test failed (120 x 1/60 < 2). Rule added to the rules library.
- Still open: generic flaw checks, plan_trial/workflow game idea, then real AI runs (game, tool, productivity).
- 22:56 flaws.py (dead controls, unreachable screens, unused models, streak without dates) wired into plan_trial repair loop. Workflow takes idea_file input. idea_dodge_game.json added. 139 tests pass. Version 0.1.1 via version store deferred (needs the real run first).
- 23:20 Dodge Drift run 47424965349 success, 9 tests, APK 44.7MB, private page https://files.instinct.com/hl2r2kvh0h0j-octavera-test-apk-dodge-drift. Tool and productivity idea files prepared (not pushed).

## User feedback on Dodge Drift (23:24)
Idea and principle nice, but too simple. Wants better graphics, more depth (levels, progression) and sounds, all produced by the AI models inside Octavera. Plan proposed to parent (not built, not pushed). See M7b plan below.

## M7b plan (proposed)
1. Richer game spec: levels (3-8, each with goal, speed, spawn rate, new obstacle type), power-ups, difficulty curve, unlock/progression, star rating. Validator checks ranges.
2. Rules library: a fixed Octavera effects kit shipped into every game (starfield/parallax, particles, screen shake, glow, tweened HUD). Part of Octavera, not per app. AI writes the game look using it.
3. Sounds: AI writes sound recipes (JSON: waveform, pitch sweep, envelope, length). Octavera's Python synth renders WAV files with stdlib at generation time. flame_audio pinned, API verified with a real analyze and test first. No paid or third-party assets.
4. Simulation harness: bot plays each level in tests; checks winnable, progression rising, no stuck states.
5. Visual check: CI renders screenshots (flutter golden) so the look is inspected, not guessed.
6. Re-run Dodge Drift as the proof; compare with 0.1.0.

## Decision (23:26)
User: stick to the original plan, record observations per milestone only. M7b (graphics, sounds, levels) is postponed until the project itself is finished. Not built. Idea-file push for tool and productivity runs awaits his yes/no.

## M7 results (23:57)
- Dodge Drift (game) 47424965349: success, analyze 0 errors, 9 tests, APK 44.7 MB.
- Focus Sprints (productivity) 47429519192: success, 0 errors, 5 warnings, 3 tests, APK 46.8 MB.
- Split Quick (tool) run 1 47429159199: FAILED (model API misuse, 2 analyzer errors, 1 test failed). Cause: prompts did not state the model class API; my flaw check also misspelled class names. Fixed, pushed.
- Split Quick run 2 47431700012: success, 0 errors, 1 warning, 2 tests, APK 49.4 MB (49,426,750 bytes).
- Weak point: test counts are low (2 to 3 for apps).

## Graphics and UI quality (user feedback, return after the plan is done)
- 23:24 Dodge Drift: nice principle, too simple. Wants better graphics, depth (levels, progression), sounds. See M7b plan above.
- 23:57 Focus Sprints: "nice app, but if we worked more on graphics, wow". Item: UI/graphics quality pass for all categories (themes, spacing, animations, icons, empty states) generated by Octavera. Not built now.

## M7 0.1.1 improvement (00:00)
Built locally, not pushed: backend/octavera/improve.py (propose up to 3 improvements, apply through validators, revert if analyze finds errors), tests/test_improve.py, plan_trial.py IMPROVE=1, package_build.py registers 0.1.0 baseline (source only) then 0.1.1 with parent 0.1.0, workflow input improve + baseline_project upload. 145 tests pass. Local package check: store shows 0.1.0 and 0.1.1 (parent 0.1.0). Not run on CI yet.
Split Quick private link published: https://files.instinct.com/nqji8z9jday0-octavera-test-apk-split-quick

## M8 (approved by user 00:02, after M7)
Build the Octavera app itself and run it on his phone. Condition: full plan, every screen in the app's own design exactly as the mockups (DESIGN_SPEC.md and mock_*/app_* images), premium, Arabic and English. Render: agreement in principle only (reason: later Google Play publish); explicit go will be asked again before opening the account at step (d).
- 12:31 proposer rewritten: stories first, weak-spot checks in code, lint rejected; analyzer infos no longer fed to proposer. 148 tests pass.
- 01:31 user tried Focus Sprints 0.1.1: good, wants better graphics in it and in all generated apps. Added to the graphics/UI quality list (generated-app design quality, after the plan, with M7b).

## M8 step (c) group 2: Builds tab + Generate restyle (2026-12-05)
- New lib/screens/builds_screen.dart: 3 tabs (Planning, Builder, Progress) in DESIGN_SPEC style.
  - Planning: real saved plan of MicroHabit Loop (assets/data/plan_result.json, from the real gen_check2/micro_habit planning run): summary, goals, non-goals, 6 stories, 4 screens, architecture, auto-repair rounds. Footer names the source.
  - Builder: App builder card + real APK artifact row (49,163,898 bytes, SHA-256 3a465777...265531b, debug-signed) from run 47439369925. Start build button only shows a snackbar: needs the backend, not hosted yet.
  - Progress: 6 stages all done (BuildStepper), gradient bar 100%, Log/History sub-tabs with the real log lines and versions 0.1.0/0.1.1 (assets/data/build_result.json).
- Generate screen restyled to mockup style: transparent app bar, glow background, PageHeader with LIVE/SAVED RUN chip, filled URL field radius 16, GradientButton. Saved-run and not-connected banners kept honest.
- Tests: widget test now checks Builds shows the saved plan labelled SAVED RUN, and Apps tab remains an honest placeholder. Golden tests added for all 3 builds tabs, EN+AR (6 goldens). New bug found and fixed: rootBundle caches asset futures per test zone, so a second app mount hung on a spinner forever; fixed by rootBundle.clear() in test setUp.
- flutter test: 8/8 pass (real output). flutter analyze: 0 errors, 0 warnings, 28 infos (27 pre-existing framework deprecation infos + 1 pre-existing dangling doc comment).
- NOT pushed. Whole app/ folder stays local until his explicit file-list approval.
- Honest limits: all Builds data is a saved run (labelled in the UI), no live backend; the Start build button is inert (snackbar only).

## M8 step (c) group 3: Apps tab (2026-12-05)
- New lib/screens/apps_screen.dart with 3 tabs, all labelled SAVED RUN, data in assets/data/apps_result.json (all numbers verified against the real artifacts in /tmp and the build reports):
  - Apps: 4 real generated apps (MicroHabit Loop 0.1.0, Dodge Drift 0.1.0, Split Quick 0.1.0, Focus Sprints 0.1.1) with real package ids and Built chips.
  - Versions: real version history (Focus Sprints 0.1.0 baseline -> 0.1.1 auto-improved; MicroHabit first run failed on tests, auto-repair fixed it; Dodge Drift 9 tests passed).
  - Downloads: the 5 real delivered APKs with exact byte sizes and SHA-256 prefixes (microhabit 50,082,002 / 5e4f2961...00133db, dodge 44,723,482 / 679c758f...71c2e8a, split 49,426,750 / dcd70763...dd9ae64b, focus 0.1.0 49,065,686 / 1444c12d...1976ccd, focus 0.1.1 49,163,898 / 3a465777...265531b), all debug-signed. Amber note: in-app downloads need the hosted backend; APKs were delivered as private file links.
- _MainTabs promoted to public MainTabs in builds_screen.dart, reused by AppsScreen.
- Widget test updated (apps tab shows real apps + SAVED RUN label). 6 new goldens (apps/versions/downloads, EN+AR).
- flutter test 8/8 pass. flutter analyze: 0 errors, 0 warnings, 29 infos (same pre-existing patterns + 1 new material-import info for apps_screen).
- NOT pushed. LaterScreen still used for the drawer placeholders (Settings, Providers, Logs) and nowhere else in the tab bar now.

## M8 step (c) group 3b: Downloads buttons (2026-12-05)
- Owner approved a mockup first, then asked for plain icons (no circles), order Download, Details (i), Delete (red x) last. Implemented in apps_screen.dart as _DownloadRow.
- Details (i): bottom sheet with the app's real idea text (from /tmp/oct/scripts/idea_*.json, stored per app in assets/data/apps_result.json).
- Delete (x): removes the row from the viewed list (local state) + snackbar "Removed from the list here. Deleting the stored files needs the backend." Honest: persisted delete needs the backend.
- Download: snackbar "In-app downloads need the hosted backend. Test APKs were delivered as private file links."
- Golden tests added for details sheet, download tap, delete result (EN+AR). Two test bugs fixed: Navigator/ScaffoldMessenger state survives pumpWidget between captures (sheets/snackbars leaked into the next capture); fixed by popping sheets and giving each capture a fresh MaterialApp key. detailApp now hides the debug banner.
- Throwaway mock test + goldens deleted after approval.
- flutter test 9/9 pass. flutter analyze: 0 errors, 0 warnings (info lints only, pre-existing patterns).
- NOT pushed.

## TO-DO for the backend step (owner request, 2026-12-05 8:45am voice)
When the hosted backend is connected, remove every "needs the hosted backend" note and make the buttons work for real:
- Downloads tab: Download actually downloads the APK; Delete deletes the stored files (not just the row on screen).
- Builds tab: Start build starts a real build.
- Generate screen: run discovery live (the LIVE chip path already exists).
- Sweep the whole app for "saved run"/"not connected"/"not hosted yet" labels and remove or replace them once data is live.

## M8 step (c) group 4: drawer screens (Dec 5, ~8:49am)
- New file lib/screens/system_screens.dart: ProvidersScreen, SettingsScreen, LogsScreen (pushed routes, same GlowBackground/spec style).
- Drawer in main.dart now pushes the three real screens (was _openLater).
- Providers: real fallback chain from backend/octavera/providers (Gemini, Groq, Cloudflare, OpenRouter, NVIDIA NIM optional, Ollama) + usage aggregated from saved discover_result.json (gemini 17 calls / 20076 tokens, cloudflare 1 / 1314). Honest notes: keys live in backend env only; live status checks need the hosted backend.
- Settings: language switch is REAL (works today, localeNotifier); rest honest info: dark-only theme, backend not hosted yet, debug signing, app version 0.1.0.
- Logs: saved real build log from build_result.json (run 47439369925, Focus Sprints 0.1.1), labelled saved run; live logs need the backend.
- Fixed bidi glitch on provider model names (forced LTR).
- flutter test 12/12, analyze 0 errors / 0 warnings. Nothing pushed.
- 09:54 Octavera app 0.1.0: run 47494825871 success (6m21s, 12/12 tests incl goldens). APK 52,256,524 bytes sha256 fcec330e...a208fa. Private page https://files.instinct.com/iidpnzgcz1od-octavera-app-0-1-0-test (ZIP 24.5MB). Debug key, minSdk 28, offline.
- 10:46 M8(d) Render: account opened (GitHub OAuth, mandoobai-dev, no card), repo access Octavera only. requirements.txt +uvicorn pushed and hash-verified (12b365a3). Deploy BLOCKED: new account hits mandatory Add Card dialog at first deploy on every free service type (web + static probed). Account-level verification gate; his older Render account deploys card-free. Awaiting his pick: Cloudflare Workers port / his older Render account / wait / card. keepalive.yml staged locally, not pushed (no URL). Render account left created-but-unused; cleanup (GitHub App uninstall, account close) needs his OK.

## M8d - 10:52 Dec 5: user picked old Render account, with strict condition
- User chose option 2 (his older card-free Render account). His condition (10:51): do NOT delete/modify/copy/look at anything else in it; only create ONE new service for Octavera; no opening other services, settings, env vars, logs, billing.
- Plan sent to parent: he tells us the old account email + login method (Google or email+password); credentials via vault only; connect GitHub as mandoobai-dev from inside the create-service flow (Render app already installed on mandoobai-dev, Octavera only; personal GitHub untouched); create one Free web service (Frankfurt, rootDir backend, approved start command, 3 env vars); smoke test /health; then push approved keepalive.yml.
- Fallbacks flagged: leftover GitHub link on our NEW account may need disconnecting (ours, not his); Google sign-in may fight the cloud browser, phone-tap fallback with him pasting the Gemini key himself.
- Waiting on: old account email + login method, and his OK on the plan.

## M8d - 10:54 Dec 5: switched to guided phone path
- User changed plan (10:53): he does the Render deploy himself on his OLD account from his phone, no access for us. Guided path sent to parent as 9 short Arabic messages: sign into GitHub as mandoobai-dev first (protects personal GitHub; Forgot-password fallback via contactmandoobai@gmail.com + vault link to update saved login), sign into old Render, New > Web Service, connect GitHub (Render app already installed on mandoobai-dev, Octavera only), pick repo, exact fields (octavera-api, Frankfurt, main, rootDir backend, pip install -r requirements.txt, uvicorn start, Free), 3 env vars with him copying the Gemini key himself from AI Studio (never in chat), deploy, card gate = stop and tell us, then send the service URL.
- Env values re-verified from code: gemini-3.5-flash-lite / gemini-3.1-pro-preview.
- On URL receipt: smoke test /health, adjust URL in approved keepalive.yml, push, verify hash, report. Render auto-deploys on push (harmless redeploy).

## M8d - 11:08 Dec 5: Octavera not listed in old Render account
- He installed Render GitHub app on mandoobai-dev (Octavera only) himself, but old Render account's repo list shows only his old project: its Git credential is tied to a different (personal) GitHub account.
- Proposed: add mandoobai-dev as a second Git Deployment Credential (Account Settings > Git Deployment Credentials > Add credential > GitHub, authorize as mandoobai-dev), then pick it in New > Web Service. Fallbacks needing his OK: F1 collaborator + app install on personal GitHub; F2 temporary public repo + Public Git URL. Card gate rule unchanged.

## M8d - 11:17 Dec 5: repo PUBLIC (temporary, user-approved F2)
- Secrets scan before flip: all 92 approved app files + backend + docs + scripts + db + workflows scanned for Gemini/Groq/OpenRouter/NVIDIA/GitHub token/private-key patterns and generic secret assignments: zero real secrets (only the repo's own scanner regexes, one dummy test key, .env.example placeholders). History safe: every main commit was a web upload of these pre-scanned files; sole committer mandoobai-dev.
- Flipped mandoobai-dev/Octavera to PUBLIC via Settings > Danger Zone as mandoobai-dev (config-b lease L-zvgdoextdtg5anwviiagpdtmmgibfb43, released, github.com outcome=success). Verified: settings "currently public" + repo page Public badge, 90 commits, clean root tree.
- Render path now: Public Git repository URL https://github.com/mandoobai-dev/Octavera, no GitHub authorization needed; personal GitHub fully out of loop. Steps relayed to him (6 short messages).
- OWE LATER (needs separate approvals): flip repo back to PRIVATE; uninstall unused Render GitHub app from mandoobai-dev; repo history junk cleanup; delete 5 Actions secrets (end-of-project list).
- Waiting on: his deployed service URL.

## M8d - 11:34 Dec 5: BACKEND LIVE + keepalive pushed
- He deployed from his phone on his old Render account via Public Git URL. Service: https://octavera-515q.onrender.com (NOT octavera-api.onrender.com).
- Smoke test: /health = HTTP 200, {"status":"ok","version":"0.1.0"}, 0.28s.
- keepalive.yml pushed to .github/workflows/ on main via web editor (upload widget prefixed the name again; removed, no junk). Byte-exact verified: sha256 75f03e7b7321066e480b531788c86110746466149d21a5a5291b62095838c4f7 matches approved local file. Pings /health every 10 min (GitHub cron delay caveat stands).
- Known limits: app not wired to backend yet (later step); saved runs not durable on free tier until Postgres wiring.
- Parked for his OK: repo back to private, uninstall Render app from mandoobai-dev, history junk cleanup, delete 5 Actions secrets, close our unused new Render account.
- Lease L-vk2y3b3q6o2lx4rf2tohgigdwysrrqt2 released, outcomes reported.

## M8e - 11:42 Dec 5: app-backend wiring done locally, live chain PROVEN
- Wired app to https://octavera-515q.onrender.com: new lib/config.dart (kBackendBaseUrl), Generate defaults to live backend (editable), Settings backend card is a real /health check (injectable stub for tests), honest text updates (builder/downloads/providers/ideas/gallery notes).
- LIVE PROOF: POST /api/v1/discover {personal_organization, count 1} against the deployed service returned HTTP 200 in 20.4s with a real AI-evaluated idea (score 70 "strong", en/ar band labels, 2026-12-05T09:42Z) - his env vars on Render are correct, response shape matches the app's parser.
- Local main.dart was stale (remote effective has _openLater/later_screen from 0.1.1); synced. flutter analyze: info-only. flutter test 12/12 with regenerated goldens (12 changed: apps_download_tap, gallery, generate, ideas, providers, settings x ar/en).
- Push plan sent for approval (option A minimal / B full app tree sync), method: short-lived fine-grained PAT, ONE commit, token deleted after. Push to main triggers CI build of new APK + harmless Render redeploy.
- Gaps: Start-build button not real (needs GitHub token on backend + endpoint), downloads not real (nothing stored on service), Ideas list = saved run (live list needs endpoint + Postgres; free Render loses JSON files), no device test with live backend yet.

## M8e - 11:53 Dec 5: PUSHED f43c776 (user-approved Option A)
- One commit on fa4e1ff: 22 files byte-verified on main, 20 stale duplicates deleted, 0 mismatches. Secrets scan pre-push: zero hits.
- Token: octavera-push-temp-dec5 (fine-grained, Octavera only, code+workflows RW, expires Dec 12). Had to add Workflows permission after GitHub rejected the workflow edit. Token in /tmp/octa_push/.gitcred (600), shred after artifact download; delete token in browser after.
- Rollback point recorded: fa4e1ff5f9149c9b650c06ae6ee28301c5b76cd5.
- Build run 47506560271 in progress; wake set (12:00 EET) to collect APK, verify sha256, deliver private File page, delete PAT, re-check Render health.

## M8e closeout - 12:05 Dec 5
- Build run 47506560271 SUCCESS. Artifact: APK 52,272,908 bytes sha256 e10f25473fc9f2c01a51f2ccc3328dc3d151c4caaf4c8ced0cf57d105cb4a476, byte-exact vs build_report.txt. AAB 51,568,502 bytes also verified.
- Delivered PRIVATE File page: https://files.instinct.com/ndb6t5f7t9io-octavera-app-test-apk-live-backend (file-01M92THK6QJ7CABSY58X1TFAFX, rev filerevision-01M92TJE3NAAC2T17D2HTZC8NZ). ZIP 23.3 MB = APK + .sha256 + build_report.txt.
- PAT 24295562 (octavera-push-temp-dec5) DELETED in GitHub UI ("No fine-grained tokens created" after), API now returns 401 for it. /tmp/pat.txt and /tmp/octa_push/.gitcred shredded, /tmp/octa_push removed.
- Render /health still 200 after the push.

## 12:10 Dec 5 - install conflict diagnosis
- His screenshot showed OLD UI. Verified delivered APK has the wiring (octavera-515q in libapp.so; old APK: absent). Both APKs versionCode 1 / 0.1.0 but DIFFERENT debug certs (fresh Flutter debug key per CI run), so Android refuses update install. Fix for him: uninstall old app, reinstall new APK (loses app-local saved runs).
- Repo fix parked for his OK: per-build version bump + persistent debug keystore via base64 Actions secret.

## 12:12 Dec 5 - release APK has no INTERNET permission (root cause of his host-lookup error)
- Repo has no android/ dir; CI scaffolds with flutter create, then builds --release. Flutter template's MAIN manifest lacks INTERNET (debug/profile only), so every release APK is network-blocked. 0.1.0 was offline so invisible.
- Verified: delivered APK permission list = only DYNAMIC_RECEIVER stub; DNS resolves publicly; /health 200 in 0.23s.
- Proposed fix (awaits his push OK): one new CI step in build-app.yml inserting INTERNET into the generated main manifest (same pattern as minSdk-28 step). Then verify permission inside next APK pre-delivery.

## 12:18 Dec 5 - INTERNET fix pushed 0d295a3 (approved 12:13)
- One commit, 1 file: build-app.yml +7 lines (INTERNET insert step after scaffold, with grep assertion). Remote sha256 b585eea1674216a8f86a19f6f1707aa9cd4f1cc3b73bb584ee6db5c1d98687ec matches local. Secrets scan zero.
- Token: octavera-push-temp-dec5b id 24296514 (Contents+Workflows RW, Octavera only, exp Dec 12). Delete after delivery. In /tmp/pat.txt (workspace, 600) + /tmp/octa_push2/.gitcred.
- Build run 47508674662 in progress; wake wakeschedule-01M92VCY8VXEZK29P35KQFY4NG at 12:25 to collect APK, verify INTERNET in manifest + sha256, deliver private page, delete PAT.

## 12:27 Dec 5 - run 47508674662 attempt 1 FAILED (transient), re-run queued
- INTERNET step itself: SUCCESS. Failure one step later: Gradle kotlin-stdlib download got HTTP 429 from repo.maven.apache.org (runner rate limit), twice incl. Gradle auto-retry. Not a code problem.
- Token cannot re-run via API (403, needs Actions:write). Re-ran failed jobs via GitHub UI (browser session). Attempt 2 queued 12:27. Wake wakeschedule-01M92VX76QZDYA8B7EMVYDFDR9 at 12:33.

## 12:37 Dec 5 - INTERNET fix DONE, APK delivered
- Run 47508674662 attempt 2 SUCCESS (re-run after Maven 429). APK 52,272,936 bytes sha256 b2b3911fb31241456b2f6f1afc06f35a3ee991a4dfb727dae100ac8bcb633d9f byte-exact vs build_report; android.permission.INTERNET verified present in manifest; backend URL string present (6 hits).
- Delivered PRIVATE page: https://files.instinct.com/b5lw7ad75fug-octavera-app-test-apk-network-fixed (file-01M92WDPAMYXAZYPXWDFX0YG1K, rev filerevision-01M92WE4XXTP13YV1F26ARVNWS). ZIP 23.3 MB = APK + .sha256 + build_report.
- PAT 24296514 (octavera-push-temp-dec5b) DELETED (list shows empty, API 401). /tmp/pat.txt + .gitcred shredded, /tmp/octa_push2 removed.
- He must uninstall old app first (versionCode still 1, fresh debug key each run). Version-bump + persistent debug key still parked for his OK.

## 12:48 Dec 5 - Start build PLAN sent (his 12:47 go: plan first, build once)
- Key finding: build-generated.yml already exists (workflow_dispatch, idea_file in scripts/, 2-job isolation: generate with keys / build without). Plan reuses it; adds idea_json text input.
- Plan: POST /api/v1/builds -> backend dispatches workflow with idea JSON; GET status polls GitHub; GET apk streams artifact. Token: HE creates fine-grained PAT (Octavera only, Actions RW only, NO contents) and puts it in Render env OCTAVERA_GH_TOKEN himself on his phone. We never see it.
- Free-only holds (public repo Actions free; Render free OK). One build at a time. Gaps stated: timing-based run matching, no durability (separate todo), no background download.
- Awaits his plan approval. His separate todo saved by main: durable ideas/runs (Postgres).

## 12:49 Dec 5 - scope addition to Start build work (his note via main)
- Generate screen: on new search, clear the "live result from server" banner + previous results immediately, show "searching and filtering" until the new result arrives; banner returns only with the new result. Widget test + golden. Same approval batch, same push list.
- Build NOT yet approved; main asked him "approve building the plan locally, no push?".

## Owner requests backlog (single list, updated 2026-12-05 13:01)
Every modification and fix he has asked for, in one place. Status: pending unless noted.
1. Durable saving of ideas and runs; new ideas must appear in Home "latest ideas" and the Ideas tab (12:47, 12:52). Saved as his todo too.
2. Ideas tab discover box must run a REAL discovery from the typed text (12:56 "why isn't this working"). Today the text is ignored; needs a small backend change (free-text category). Awaiting his OK on the approach.
3. Downloads tab: real download of the stored APK and real delete of stored files, not just the on-screen row (8:45 voice list).
4. New Generate search clears the "live result" banner and old results immediately, shows searching/filtering, banner returns only with the new result (12:49). IN the current local Start build scope, with widget test + golden.
5. Builds tab: Start build starts a real build (8:45 voice list). IN the current local scope.
6. Sweep the whole app for "saved run / not connected / not hosted yet" labels and remove or replace them once data is live (8:45 voice list). Do after 1-5 land.
7. Stable signing key + version bump so updates install without uninstall-first (recurring pain). Needs his OK (keystore decision).
8. Graphics quality pass for generated games and Focus Sprints graphics (M7 feedback 23:24, parked until the plan is done).
9. Sounds and levels for generated games (same M7 feedback thread).
10. Logo and font choice (raised earlier, parked).
11. Ideas tab: saved ideas should look like the ideas he sees in the screenshots (12:52), i.e. real cards not empty filters.
12. End cleanup, his OK each: repo back to private, delete the 72 junk prefixed duplicates, optional history rewrite, delete the 5 Actions secrets, uninstall the Render GitHub app, close the unused new Render account.
13. Octavera name check on Google Play (parked).

## M8 step (d): real Start build + searching state (Dec 5, 13:10, LOCAL ONLY, not pushed)
- Backend: new octavera/github_builds.py (GitHubBuilds: dispatch build-generated.yml with idea_json, poll run, map stages queued/generating/building/done/failed, fetch build-result artifact, extract APK + sha256; token only from OCTAVERA_GH_TOKEN env). api.py: POST /api/v1/builds, GET /api/v1/builds/latest, GET /api/v1/builds/{id}, GET /api/v1/builds/{id}/apk. 13 new tests, full backend suite 161/161 pass.
- Workflow: build-generated.yml gained an optional idea_json input + a materialize step (writes scripts/idea_from_api.json, validates JSON); manual idea_file path unchanged. YAML validated; materialize logic dry-run locally.
- App: new services/backend_builds.dart (injectable fetcher). Generate screen: new search clears the live banner and previous results immediately, shows a "searching and filtering" card and a SEARCHING header chip until the new result lands (his 12:49 note); each LIVE idea card has a real Start build button (POST /api/v1/builds) with honest snackbars for queued/busy(409)/no-token(503)/failure. Builds tab: live build card on top of Builder (polls latest every 20s while active, 4-stage chips, failing step named on red, Download APK copies the backend APK link on green; quiet when no builds or backend down). main.dart passes BackendBuilds() and lost dead _openLater (was an analyze warning, fatal under CI's analyze step).
- Tests: 9 new widget tests (searching state clear/restore, error keeps cleared state, Start build posts the idea, 409 and 503 honest messages, live card poll-to-done + clipboard link, failed step shown, 404 quiet, URL/payload sanity). Full app suite 21/21 pass, analyze 0 errors 0 warnings (30 pre-existing deprecation infos).
- Goldens: 4 new, visually inspected: generate_searching_en, generate_live_en (idea cards with Start build), builds_live_done_en, builds_live_done_ar (RTL).
- Push hazards found by full-tree diff vs main (0d295a3): local build-app.yml was STALE (missing the owner-approved Normalize step) so it was rebuilt as main's version + 6 approved-list entries for the new files; WITHOUT those entries CI would delete the new files at build time. app/lib/1-main.dart (stale junk twin) must be deleted in the same push or CI normalize reverts the new main.dart. keepalive.yml exists only on main; do not delete. Push must be per-file, never add -A.

## Grey-screen fix + saved-run Start build (Dec 5, 15:10, LOCAL ONLY until pushed; rollback point main a7671d1)
- Cause (code-proven, device evidence not available): the backend returns "score": null with HTTP 200 when a manager fails (collaboration.py: status blocked, no score from partial data). GenerateScreen hard-cast score to a Map inside the FutureBuilder, so the whole body threw and release mode painted the default grey error box (only the transparent app bar arrow stayed). Reproduced with a widget test before the fix.
- Fix: result cards are null-safe (no score shows "No score: a manager failed during evaluation" and no Start build button for that idea), results list and every idea field are read defensively, each card is wrapped so one bad card shows a small readable placeholder, saved-asset load errors show text instead of a spinner. main.dart installs a readable error widget (EN + AR + the exception text) instead of Flutter's grey box.
- Saved-run Builder tab: Start build now calls the real backend with the idea file of the saved app (idea_focussprints.json for Focus Sprints) and shows the same honest queued/busy/no-token messages; without a backend client (tests/goldens) it keeps the old fallback text.
- Files: app/lib/screens/generate_screen.dart, builds_screen.dart, services/backend_builds.dart, l10n.dart, main.dart; new test/resilience_test.dart (10 tests) and test/goldens/generate_blocked_en.png; build-app.yml approved list (+2 entries). Backend untouched.
- Tests: app 31/31 (21 old + 10 new), backend 161/161, analyze 0 errors 0 warnings (33 pre-existing deprecation infos), all old goldens unchanged.
