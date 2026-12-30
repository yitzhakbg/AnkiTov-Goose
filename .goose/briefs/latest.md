# Monitoring — 2026-11-15 biweekly tool drift sweep (REPORT ONLY, owner-gated; nothing upgraded)

- **goose**: 1.59.0 vs v1.59.1 (2026-11-14) — behind 1 patch. Review: 2026-11-29.
- **xerj**: v1.0.0-rc.101 vs v1.0.0-rc.102 (xerj-org/xerj) — behind 1 rc. Review: 2026-11-29.
- **bili (billion-context)**: local reports "dev (unknown)" vs v0.1.214 (2026-11-14, ranxianglei/billion-context) — version unresolvable, treat as behind. Review: 2026-11-29.
- **headroom**: headroom-ai 0.39.1 (venv) vs 0.44.0 PyPI (2026-11-10) — behind 5; `deploy-headroom.sh` pin `HEADROOM_VERSION="0.32.1"` is stale vs the live venv. Review: 2026-11-29.
- **context-mode**: local version unresolvable ("vunknown" per `context-mode doctor`) vs v2.2.0 (2026-11-14, mksglu/context-mode) — doctor itself flags WARN. Review: 2026-11-29.
- **obscura**: 0.2.6 vs v0.2.7 (2026-11-13, h4ckf0r0day/obscura) — behind 1. Review: 2026-11-29.
- **buzz**: 0.5.17 (apt deb, installed 2026-08-18) vs desktop-v0.5.30 (2026-11-14, block/buzz) — behind 13 point releases; `~/Downloads/Buzz_0.5.27_amd64.AppImage` downloaded but never installed. Review: 2026-11-29.
- **code-graph**: @sdsrs/code-graph 0.189.0 vs 0.193.0 npm — behind 4. Review: 2026-11-29.
- Note: memory-category sweep skipped this run — memory tools unavailable in this session (laptop-side); categories goose-scheduler / user-environment / model-strategy / context-mode-trial / ninfer-3090-setup not re-checked.

# Session Handoff Brief

# Sync log — 2026-11-15 biweekly ecosystem-sync
**agentos-kit (Job 1):** horizon was 2026-11-05 (`c8da692`). No new briefs since horizon (latest.md head still 2026-08-17; residue brief 2026-11-15 is AnkiTov-C project residue, not goose-tooling lessons). Memory-category sweep skipped — memory tools unavailable this session. goose upstream shipped v1.58.0–v1.59.1 since horizon; one doc-affecting gap found and fixed: **scheduler now honors recipe `settings` (v1.58.0, PR #13138)** — updated `docs/goose-gotchas.md` + `templates/digest-recipe.yaml`, committed `40cdbe5` (2026-11-15) and pushed to origin. Other upstream changes (subagent delegate resume, context-relevance opt-in, context window report, goose-doc-guide HTTP(S) docs roots) noted but not doc-critical for the kit today.
**Drift sweep (Job 2):** 8 tools checked, 0 current — all behind or version-unresolvable (see Monitoring block above for per-tool gaps + 2026-11-29 review dates). Nothing upgraded, per owner-gate rules; AnkiTov-C git state untouched.
- **Timestamp:** 2026-08-17T11:56:00+03:00
- **Base Commit:** `44835e61` (`nursnlrk`) on bookmark `gui-rewire-v2`
- **Current Phase:** Prong 1 / UI Modernization & Recipe Layer Consistency
- **Active Working Set:**
  - `recipes/bootstrap-session.yaml`
  - `recipes/debrief-session.yaml`
  - `recipes/compact-context.yaml`
  - `recipes/archive-chat.yaml`
  - `backend/resources/dashboard/imp-console.html`
  - `backend/resources/dashboard/locales/*.json`
- **Validation Status:** `cargo check` PASS (backend and workspace)
- **Completed in Last Session:**
  - Diagnosed legacy schema and dead extensions across context preservation recipes.
  - Upgraded context preservation recipes (`bootstrap`, `debrief`, `compact`, `archive`) to official modern Goose schema.
  - Implemented `.goose/briefs/` handoff artifact pattern and seeded initial `latest.md`.
  - Configured persistent MOIM behavioral invariants in `~/.goose/guardrails.md`.
- **Immediate Next Actions:**
  1. Commit uncommitted dashboard and locale adjustments via `jj commit`.
  2. Test interactive flow of `/bootstrap-session` and `/debrief-session`.
- **Blockers / Gotchas Discovered:**
  - `cargo clean -p backend` required when rebuilding after changing static locale JSON assets.
