---
type: note
title: Workflow Additions (2026-12) — Antigravity & voice, CUA Driver, NotebookLM ad-hoc, Decisions grading, Spend report
---

# Workflow additions — December 2026

Canonical inventory of the workflow changes added to the AnkiTov + Goose environment in
December 2026. Supplements `docs/skills-and-workflow-2026-10.md` (the October 2026 baseline)
and the 2026-12-15 stack items already in service: per-lane model router + rate-limit watcher,
`rtk` token killer, `context-mode`, `xerj`, `gbrain`, `HyperFrames`.

Operational deep dive for computer-use tooling (permissions, remote hosts, Linux notes) is the
runbook `docs-repository/internal-runbooks/computer-use-tooling.md` in AnkiTov-C (private).

---

## 1. Antigravity + `agy` CLI — the agent-first front door

**Installed (2026-12-17)**

| Piece | Where | Version |
|---|---|---|
| Antigravity IDE (Google, agent-first) | `/Applications/Antigravity.app` (`com.google.antigravity`) | 2.41.2 |
| Standalone CLI `agy` | `~/.local/bin/agy` (on PATH) | 1.5.32 |

Both authenticate with the Google account (`agy login`; profile under `~/.gemini`). They draw on
the **Google AI Pro subscription quota** (`agy usage` shows Gemini 5-hour / weekly limits) — not
on the `GEMINI_API_KEY` pay-as-you-go billing. Models (`agy models`): Gemini 4 Carbon / Hydrogen /
Neon (low → xhigh), Orchestrator variants, plus Claude/GPT options when subscribed.

**How it fits our workflow**

- **Second agent front-end next to goose.** `goose` stays the orchestrator for the task board,
  hive lanes, recipes and scheduled jobs; Antigravity/`agy` is the IDE-paired coding + voice
  assistant for hands-on engineering sessions in the same repos.
- **Interactive TUI:** run `agy` in any repo dir. Useful flags: `--add-dir`, `--agent`,
  `--mode accept-edits|auto|plan`, `--effort none|low|medium|high|xhigh|max`, `--model`,
  `--sandbox`, `--continue` / `--conversation` / `--resume`.
- **One-shot / scripted:**
  - `agy -p "prompt"` (`--print`) — non-interactive single turn.
  - `--output-format text|json|stream-json`, `--json-schema <schema>` for structured output.
  - `--input-format stream-json` — NDJSON one message per line, a turn per message.
  - `--print-timeout` (0 = wait for completion).
- **Web UI / hub:** `agy --hub` (default port 4400; `--hub-port`).
- **Remote control (web/mobile):** `agy remote-control start|status|stop`.
- **ACP server:** `agy acp` (Agent Client Protocol over stdio) — for ACP-capable clients/editors.
- **MCP client:** `agy mcp add <name> <cmd> [args...]` (or an http URL), `agy mcp list`,
  `enable|disable|remove`. Flags `--env KEY=val` / `--header` for credentials (prefer env).
- **Plugins / conversations:** `agy plugin import <source>` (gemini/claude), `plugin install`,
  `plugin list`; `agy conversations list|clean|compact`.

**Guardrails**

- Keep `--dangerously-skip-permissions` off unless the session is sandboxed (`--sandbox`);
  default to plan / accept-edits.
- Do not paste secrets/keys into prompts or workspace files; Antigravity processes data in
  Google's cloud under the AI Pro plan.
- Do not put Antigravity in the hive lane launch path — lanes stay goose/buzz-driven.
- Verify which quota you are spending: `agy usage` = AI Pro subscription quota; API spend is
  reported separately by the Monday spend report (§5).

### 1.1 Voice input

- **Live voice mode in the interactive TUI** (CLI ≥ 1.5.0): press **F6** or type `/voice`.
  `/voice duplex [on|off]` toggles continuous full-duplex conversation. Speech-to-speech runs
  through Gemini Live and counts against the same AI Pro Gemini quota (`agy usage`).
  macOS needs the hosting terminal's Microphone TCC permission (System Settings → Privacy &
  Security → Microphone).
- **`agy mic-serve`** — "serve this machine's microphone to a CLI on another host". Listens on
  `--addr` (default `127.0.0.1:4713`); keep it on loopback and reach it from the other host with
  an SSH tunnel (`ssh -L 4713:127.0.0.1:4713 <host>`), e.g. speak on the Mac into an `agy`
  session running on ub3090/leno.
- **What to use voice for:** dictating the task statement for a new card, follow-ups while
  reviewing a diff, and hands-free walkthroughs — the speech-to-text is live, so the agent can
  read back and act while you talk.

### 1.2 In tandem with CUA Driver

CUA Driver is an MCP server (63 tools on macOS), and `agy` is an MCP client, so one agent can
take a **voice** request and finish it with **desktop hands**:

```bash
agy mcp add cua-driver ~/.local/bin/cua-driver mcp     # once; same daemon + TCC grants as goose
```

Then a spoken request → `agy` plans/edits code or calls `cua-driver` tools (`list_apps`,
`get_window_state`, `click`, `type_text`, `verify_state`, …) to drive a GUI that has no API.
Division of labour:

| Layer | Tool | Job |
|---|---|---|
| Voice + reasoning + edits | Antigravity / `agy` | hear the task, plan, edit code, call MCP tools |
| Hands & eyes on the desktop | CUA Driver | click / type / screenshot / verify GUI state |
| Orchestration + memory + schedule | goose (+ board, recipes, gbrain) | own cards, hive lanes, scheduled jobs |

Rules: prefer an app's API/CLI over GUI automation (CUA Driver's own first rule); enable only
one CUA Driver MCP server per session (each answers for its own host — remote hosts are SSH
stdio MCP entries, see §2); never automate TCC/consent dialogs.

---

## 2. CUA Driver — computer use (trycua/cua)

**Installed 2026-12-17:** v0.73.7 on Mac (`/Applications/CuaDriver.app` + `~/.local/bin/cua-driver`),
leno (`ybg@100.111.137.43`) and ub3090 (`ybg@100.116.49.86`) (both `~/.local/bin/cua-driver` +
`~/.config/systemd/user/cua-driver.service`). Telemetry disabled on all three.

- **macOS TCC — GRANTED 2026-12-17:** Accessibility ✅ + Screen Recording ✅
  (`cua-driver permissions status --json` → both `true`). The guided flow is
  `cua-driver permissions grant` (walks the two System Settings switches, then takes a test
  screenshot). The daemon keeps running under `~/Library/Caches/cua-driver/cua-driver.sock`.
  Smoke test: `cua-driver call list_apps '{}'`.
- **goose extension:** `~/.config/goose/config-permanent.yaml` has a `cua-driver` entry,
  `enabled: true`, `cmd: /Users/ybg/.local/bin/goose-mcp`, `args: [cua-driver]` (→
  `~/.local/bin/cua-driver mcp`). Loads in **new** chats (restart goose Desktop after config
  edits; a Desktop settings-save can rewrite the file — re-check with
  `grep -n cua-driver ~/.config/goose/config-permanent.yaml`).
- **Remote hosts:** one stdio MCP entry per host, e.g. `ssh -T -o BatchMode=yes ybg@100.116.49.86
  /home/ybg/.local/bin/cua-driver mcp` (works with or without the daemon; the connection owns
  its runtime). Linux GNOME 50: **XWayland apps only** (`GDK_BACKEND=x11` + the session's
  `XAUTHORITY=/run/user/1000/.mutter-Xwaylandauth.*`); the WinRects GNOME-Shell helper is
  unsupported on GNOME ≥ 50 and was removed — do not install it.
- **Safety:** standard permission mode; never `--dangerously-bypass-approvals`; input to OS
  consent dialogs is refused by design; the overlay shows on the physical display; use
  `run_steps` for batched actions (element tokens are per-session).
- **Not a host:** hetzner (headless VPS — SSH/API only).

## 3. NotebookLM ad-hoc throwaway lane

- CLI: `~/.local/bin/notebooklm` (notebooklm-py **0.8.5**). Auth: default profile cookies
  (`~/.notebooklm/profiles/default`).
- `scripts/nlm/nlm-adhoc.py` (AnkiTov-C main) + wrapper `~/bin/nlm-adhoc`: one command =
  create notebook → add sources (URL / local file / inline) → wait until all `ready` →
  cited `ask` → generate slide deck → download PDF/PPTX → `manifest.json` in the out dir.

```bash
nlm-adhoc --title "Topic" \
  --source "https://example.com/page" --source /tmp/notes.txt \
  --ask "What matters for AnkiTov? Cite sources." \
  --slides "Detailed deck for the AnkiTov team: ..." \
  --download pdf,pptx --out-dir ~/Documents/nlm-adhoc/2026-12-17-topic
```

- Flags: `--slides-format detailed|presenter`, `--slides-length default|short`, `--language en`,
  `--notebook ID` (reuse), `--cleanup` (delete the notebook at the end), `--json`.
- **Throwaway lane only.** Long-lived registered notebooks (core, walkthrough, …) still go via
  `scripts/nlm/ankitov-nlm.py` / `~/bin/nlm` and `specs/notebooks-registry.yaml` — never the
  ad-hoc script.
- Gotchas handled in the script: Google Docs source adds can exceed the CLI's 30 s default
  (`--timeout 120` + reconcile against `source list`); `/tmp` is a symlink on macOS (script
  resolves the path and passes `--follow-symlinks`).
- Used for: the 2026-12-17 Google Developer newsletter brief and the 2026-12-17 refresh of the
  Goose Community Tour deck (throwaway notebook: public sources in → cited answer + slide deck out).

## 4. Gemini Decisions API grading client (`gemini-decision-1`)

Adopted **2026-12-17** for grading. Rust client landed on AnkiTov-C main (`5edcb91c`):

| Item | Detail |
|---|---|
| Service | `backend/src/services/decisions_client.rs` — `DecisionsClient` (`evaluate`, `grade_answer`), `DecisionRequest` / `DecisionResponse` / `GradingResult`; primitives `noul`, `score`, `choice` |
| Controller | `backend/src/controllers/management/decisions.rs` — `POST /api/v1/management/decisions/evaluate` (raw request) and `POST /api/v1/management/decisions/grade` (card_front / reference / student_answer) |
| Wiring | `services/mod.rs`, `controllers/management/mod.rs`, `app.rs` (after `jev::routes()`) |
| Endpoint | `https://generativelanguage.googleapis.com/v1beta/decisions`, header `x-goog-api-key` |
| Env | `GEMINI_API_KEY` (fallback `GOOGLE_API_KEY`); `ANKITOV_GRADING_PROVIDER=gemini_decisions` (aliases `gemini-decisions`, `gemini_decisions_api`, `decisions`, `gemini`) selects Decisions; unset/`jev` = existing legacy grader; `ANKITOV_DECISIONS_ENDPOINT` / `ANKITOV_DECISIONS_MODEL` override |
| Model | `gemini-decision-1` |

Trial-validated grading request (verbatim in the client):

- Input text: `Card front: {front}\nReference answer: {reference}\nStudent answer: {student_answer}`
- `correct` — **noul** ("Is the student's answer a correct and adequate response to the card,
  judged against the reference answer?"), true/false descriptions as shipped in
  `grading_criteria()`. Verdict: `correct = noul >= 0.5`.
- `quality` — **score**, rubric 0–3 ("Wrong, empty or off-topic answer." → "Complete and correct
  answer.").

Trial results (2026-12-17, 70 calls, 70/70 HTTP 200): grading 50/50 correct (Brier 0.0041,
high-confidence 46/46), defect-choice 75% (5 misses), mean quality 1.49, **$0.0025 total**,
~0.31 s/decision. Evidence: `specs/qa/decisions-api-trial.md` (AnkiTov-C).

Tests: 8 unit + 3 offline integration (`backend/tests/decisions_client_smoke.rs`) + 1 ignored
live test:

```bash
GEMINI_API_KEY="$(security find-generic-password -s Gemini_API_Key -w)" \
  cargo test -p backend --test decisions_client_smoke -- --ignored --nocapture
```

**Card QA stays on `scripts/qa/llm_review.py`** (DeepSeek via OpenCode Go headroom `:8791`) —
unchanged; the Decisions client is for student-answer grading, not card QA.

## 5. Monday Google spend report

- Script `~/bin/google-spend-report.py`; LaunchAgent `~/Library/LaunchAgents/user.ybg.google-spend-report.plist`
  (`user.ybg.google-spend-report`, Mondays 09:30, `Program` = script path).
- What it does: scans `~/.headroom/savings_events.jsonl` (the local headroom `:8789` google-direct
  proxy that fronts `generativelanguage.googleapis.com`) for `gemini*`/`gemma*` models, sums
  month-to-date input tokens, estimates net and list spend (`NET_PER_MTOK=0.30`,
  `LIST_PER_MTOK=1.47`), compares against the cap in `~/.config/google-spend-report/conf`
  (`CAP_USD=120`), writes `~/.local/state/google-spend-report/<date>.md`, logs to
  `~/Library/Logs/google-spend-report.log`, raises a macOS notification, exits 2 on alerts.
- Billing facts it tracks: AI Studio project "Use for AnkiTov"; owner bought **$25 credits**;
  spend cap **$120** (must exceed month-to-date spend or API returns 429); auto-reload OFF —
  credits draw first. **After the Jan 1 PST monthly reset, lower `CAP_USD` in the conf to $50.**
- Caveat: estimate only — callers that bypass `:8789` (direct REST, the Decisions trial script)
  are not in the event log; the authoritative number is the AI Studio spend page.
  Antigravity/`agy` uses the AI Pro subscription quota, not the API key billing.

## 6. File map

| What | Where |
|---|---|
| Antigravity IDE | `/Applications/Antigravity.app` |
| `agy` CLI | `~/.local/bin/agy` |
| CUA Driver app / CLI | `/Applications/CuaDriver.app`, `~/.local/bin/cua-driver` |
| CUA driver socket | `~/Library/Caches/cua-driver/cua-driver.sock` |
| goose cua-driver extension | `~/.config/goose/config-permanent.yaml` (`cua-driver`, enabled) |
| goose MCP wrapper | `~/.local/bin/goose-mcp` (`cua-driver` → `cua-driver mcp`) |
| NotebookLM CLI | `~/.local/bin/notebooklm` |
| NotebookLM ad-hoc | `AnkiTov-C scripts/nlm/nlm-adhoc.py`, wrapper `~/bin/nlm-adhoc` |
| Decisions client | `AnkiTov-C backend/src/services/decisions_client.rs` + `controllers/management/decisions.rs` |
| Decisions trial record | `AnkiTov-C specs/qa/decisions-api-trial.md` |
| Spend report | `~/bin/google-spend-report.py`, `~/.config/google-spend-report/conf` |
| Computer-use runbook | `AnkiTov-C docs-repository/internal-runbooks/computer-use-tooling.md` |

## 7. Delta 2026-12-21 → 2026-12-30 (environment refresh)

- **Model serving**: `modelgate` on ub3090 (`100.116.49.86:8080`, Tailscale-only) is the default
  model gateway — reads the request's `model` field and auto-swaps `qwen4-35b-a3b` (127.0.0.1:8102,
  default resident) ↔ `inkling-2-mini` (127.0.0.1:8101), serialising swaps and reverting to the
  default after 1200 s idle. Strata (Qwen3.8-Flash-Next) retired 2026-12-10; qwen3.8-27b vLLM
  compose stack fully deleted 2026-12-13. Never hand-stop engines — modelgate owns the GPU.
- **Headroom proxies**: `:8787` OpenRouter · `:8789` Google AI Studio (`--backend anthropic`
  required) · `:8791` OpenCode Go (hive lanes + `scripts/qa/llm_review.py`) · `:8790` bili
  fallback. `HEADROOM_OUTPUT_SHAPER=0` everywhere (breaks goose streaming).
- **Google lane discipline**: `context_limit` 131072 on all `custom_google_direct.json` models
  (Dec 22 burn fix — compaction at ~105k). Gotcha: Desktop provider re-save can clobber
  `context_limit` back to 32768 — recheck after any configure/settings-save.
- **hive-llm-bounce daemon**: LaunchAgent `user.ybg.hive-llm-bounce` (120 s tick,
  `hive/scripts/hive-llm-bounce.sh`) detects Claude 5h-quota rate limits in lane logs and swaps
  the hive route down the chain (claude* → opencode-go → openrouter → google-neon), respawning
  affected lanes, then auto-reverts on quota reset.
- **Drift-gate CI self-healing** (T-314): push trigger + daily cron 45 10 * * *, gitleaks pinned
  on the runner, mirror push via `MIRROR_TOKEN` secret; heals mirror drift (rsync no-delete +
  tracked-file prune) then re-verifies parity. Mac watchdog is a dead-man backstop only.
- **Trial supervisor hardened** (T-324): dedicated `ankitov-trials` system user + sandbox unit;
  T-325 (network-namespace isolation) closed won't-do. Source of truth:
  `AnkiTov-C deploy/hetzner/trials/`.
- **Late-Dec integrations**: Facebook page posting pipeline (system-user token in Keychain
  `Facebook_AnkiTov_Page_Token`, `AnkiTov-C scripts/social/fb.py`); Discord server provisioned
  via bot API (invite discord.gg/R9yGqBRQhG); GCP ops service account (`ankitov-ops@…`,
  project 1009833309964) + OAuth web client for Google login (T-345); Israel trademark filing =
  class 42 only (owner ruling); **hive lane key rotation 2026-12-30 — all previously stored lane
  pubkeys are stale**, harvest fresh from `hive/.run/logs/<lane>.log` `pubkey=` lines.
- **Memory**: gbrain is the shared brain (MCP + CLI); goose global memory trimmed to keeper
  categories with the rest migrated to gbrain entities (`goose-mem/<category>`); context-mode
  2.2.20 wired as MCP extension.
