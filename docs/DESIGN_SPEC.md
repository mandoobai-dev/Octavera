# AI App Factory: Design Spec v1 (locked Dec 4, 2026)

Source of truth: owner chose image 6 ("Mission Control" style) and approved the mockups with the copper accent. This supersedes the plan's word "navy" (docs/PLAN_AR.md sec. 7, docs/MASTER_SPEC_EN.md sec. 12 say "deep navy, purple and blue accents"). Colour values are estimates from a JPEG; confirm on a real phone.

## Colour (dark only)
| Token | Value |
|---|---|
| background | #0E0A12 (to #120D17), soft copper radial glow top-right ~20%, violet glow bottom-left ~12% |
| surface | #171220, border white 9%, radius 16 |
| surface-raised | #1D1727 |
| text | #F2ECE6 |
| text-secondary | #9A8FA3 |
| text-muted | #8C8296 (labels), #6F6578 (decorative only) |
| accent (primary) | copper #D98A5B; button gradient #D98A5B to #B8603F to #8A3F6B |
| tint-violet / tint-blue | #7B5CF0 / #4C8DF6 |
| status ok / degraded / failed / info | #4CD07D / #E8B34A / #E5546B / #3FC7B7 |
Status colour always comes with a text label.

## Type
- UI: Inter or Geist style sans. Headline 34 light, tight spacing. Body 14 sp minimum.
- Section header: serif italic numeral (I., II.) in copper, hairline, small uppercase mono label (English only). Instrument Serif Italic or Fraunces Italic.
- Tile labels and values: mono, 11-12 sp (JetBrains Mono or Geist Mono).
- Arabic: IBM Plex Sans Arabic for UI. No italics, no letter spacing, normal case. Numerals Arabic-Indic when UI language is Arabic. Upright Naskh/serif only for the numeral header.
- Fonts open licence (OFL), bundled as assets, not fetched at runtime.

## Components
Section header, status tile (label, dot, value, hint), manager card (number badge tinted per manager, name, role, status chip, provider box, last-run box), score ring + evidence bar, criterion row with gradient bar (violet to copper), primary gradient card button, chips, stepper, artifact row. Min tap target 48 dp. Gradients are static, no blur layers.

## Layout
One column. Bottom nav: Home, Ideas, Managers, Builds, Apps. Settings, Providers, Logs in a drawer. Full RTL mirroring with directional padding and mirrored arrows and progress direction.

## Screen map (15 plan screens)
1 Dashboard: 7 stat tiles (2 per row, 7th full width) + primary action + latest ideas.
2 Idea Discovery: search/idea input + ranked list with score chip.
3 Idea Details, 4 Scoring and Manager Reports: ring (overall /100), evidence confidence bar, 8 criteria with points out of weights, manager votes, strengths, weaknesses, risks, recommendation. Scores shown only as computed by backend code.
5 AI Managers: 8 cards.
6 Research Sources: rows with enable switch, last fetch, rate-limit chip.
7 Project Planning: roman-numeral sections.
8 App Builder, 9 Live Build Progress: stepper, progress bar, log and history tabs.
10 My Applications, 12 Version History: project cards with status chip.
11 APK and ZIP Downloads: artifact rows with size, SHA-256, signing status, version.
13 Settings, 14 Provider Management, 15 Usage and Logs: status-tile row, quota bars.

## Rules carried from the plan
Sample data is labelled "SAMPLE DATA" until real data exists. No fake results shown as real (spec sec. 16). Design gallery screen first (every component, AR and EN) and checked from a real screenshot before real screens.

## Not decided
Exact font files, final hex values after a phone check, backend host, Supabase, Gemini (waiting on the owner).
