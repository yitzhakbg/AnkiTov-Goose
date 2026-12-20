#!/bin/bash
# ankitov-notebook-export.sh — regenerate merged Gemini Notebook sources for AnkiTov-C
# and push them to Google Drive so the Drive-synced notebook sources pick up changes
# automatically.
#
# Target: "Synced AnkiTov Files for Gemini Notebook" at the REAL My Drive root
# (folder ID 1Wu8sidOvFmu6DOujpt6ajpX6ZnznQjPp). The gdrive remote's config scopes
# its root to the "Goose Backup Bundles" folder (root_folder_id), so this push
# overrides with --drive-root-folder-id root. Other gdrive: users (backup scripts)
# are unaffected — the override is per-command, here only.
#
# Change-aware: merge_docs.py always runs (cheap, ~1s) plus gbrain_memory.py
# (generates the 08-gbrain-memory.md memory-layer digest from active gbrain
# facts), but the rclone push only fires when the 9 merged outputs differ from
# the last successful push. Safe to run on any cadence (launchd: every 30 min
# under user.ybg.ankitov-notebook-export — owner directive 2026-10-28: `nlm ask`
# self-syncs on demand, so the cron job is only a backup sweep).
#
# T-161 (2026-10-18): non-blocking NotebookLM stale-check + 05-code-core.md refresh.
#   - The 5 Drive-linked sources (00-overview..04-launch-marketing) auto-sync from
#     Drive in ~5-7 min after rclone copy — NEVER delete/re-add them (destroys
#     citation history, burns rate limits).
#   - 05-code-core.md is a static type=markdown source (Drive-linked .md is NOT
#     supported by `notebooklm source add-drive` — only Docs/Slides/Sheets/PDF).
#     When its sha256 changed, refresh it by delete + re-add via the notebooklm CLI.
#     This is NON-BLOCKING: any notebooklm failure logs a warning and the script
#     still exits 0 — the Drive export gate is never broken by NotebookLM.
set -u
LOG="$HOME/Library/Logs/ankitov-notebook-export.log"
OUT="/Volumes/YBG1TB4Mac/AnkiTov-C/.goose/notebook-export"
SNAPSHOT_DIR="$HOME/Library/Logs/ankitov-notebook-export.snapshot"
NOTEBOOK_ID="7bfd98e6-3511-4e40-b223-64d0e0ca9716"
NLM="$HOME/.local/bin/notebooklm"
DEST="gdrive:Synced AnkiTov Files for Gemini Notebook"
stamp() { date '+%Y-%m-%d %H:%M:%S'; }
echo "$(stamp) === notebook-export run start ===" >> "$LOG"

if ! python3 "$OUT/merge_docs.py" >/dev/null 2>>"$LOG"; then
  echo "$(stamp) merge_docs.py FAILED — aborting (Drive left as-is)" >> "$LOG"
  exit 1
fi

# --- gbrain memory layer (08-gbrain-memory.md, added 2026-12-20) ---
# Generates a deterministic digest of ACTIVE gbrain facts (world + private,
# credential-like strings masked). NON-BLOCKING: a DB/psql failure logs a warning
# and leaves the previous 08 file as-is so the Drive push still proceeds.
if python3 "$OUT/gbrain_memory.py" >> "$LOG" 2>&1; then
  :
else
  echo "$(stamp) WARNING: gbrain_memory.py FAILED — 08-gbrain-memory.md left as-is (non-blocking)" >> "$LOG"
fi

FILES=(00-overview.md 01-specs-core.md 02-project-knowledge.md 03-docs.md 04-launch-marketing.md 05-code-core.md 06-outreach.md 07-live-state-and-hive.md)
[ -f "$OUT/08-gbrain-memory.md" ] && FILES+=(08-gbrain-memory.md)

# --- Change detection: diff freshly generated files against last-uploaded snapshot ---
# Keep a snapshot of the last successfully uploaded files. If nothing changed, skip
# the entire upload (both Drive rclone push and NotebookLM source refresh).
mkdir -p "$SNAPSHOT_DIR"
changed=0
for f in "${FILES[@]}"; do
  if ! diff -q "$OUT/$f" "$SNAPSHOT_DIR/$f" >/dev/null 2>&1; then
    changed=1
    break
  fi
done

if [ "$changed" -eq 0 ]; then
  echo "$(stamp) all ${#FILES[@]} files unchanged since last upload — skip" >> "$LOG"
  echo "$(stamp) === run end ===" >> "$LOG"
  exit 0
fi

echo "$(stamp) file changes detected — proceeding with upload" >> "$LOG"

RCLONE=/opt/homebrew/bin/rclone
if [ ! -x "$RCLONE" ]; then
  echo "$(stamp) rclone not found — push skipped, will retry next run" >> "$LOG"
  exit 1
fi

if printf "%s\n" "${FILES[@]}" \
    | "$RCLONE" copy "$OUT" "$DEST" --drive-root-folder-id root --files-from - >> "$LOG" 2>&1; then
  # Update snapshot only after successful upload
  for f in "${FILES[@]}"; do
    cp "$OUT/$f" "$SNAPSHOT_DIR/$f"
  done
  echo "$(stamp) rclone push to $DEST OK (snapshot updated)" >> "$LOG"
else
  echo "$(stamp) rclone push FAILED (see rclone output above) — will retry next run" >> "$LOG"
  exit 1
fi

# --- T-197 (2026-10-27): instant Drive-source refresh (non-blocking) ---
# The 5 Drive-linked sources (00-overview..04-launch-marketing) auto-sync from
# Drive in ~5-7 min. `notebooklm source refresh <id>` forces the re-index
# immediately so a Goose query right after a push sees current content.
if [ -x "$NLM" ]; then
  DRIVE_IDS=$("$NLM" source list -n "$NOTEBOOK_ID" --json 2>>"$LOG" \
    | python3 -c "import json,sys
try:
    d=json.load(sys.stdin)
    for s in d.get('sources',[]):
        if s.get('type')=='google_drive':
            print(s['id'])
except: pass")
  for did in $DRIVE_IDS; do
    "$NLM" source refresh "$did" -n "$NOTEBOOK_ID" >> "$LOG" 2>&1 \
      && echo "$(stamp) Drive source $did refresh requested" >> "$LOG" \
      || echo "$(stamp) WARNING: Drive source $did refresh FAILED (non-blocking)" >> "$LOG"
  done
fi

# --- Non-blocking refresh of static (non-Drive-linked) NotebookLM sources ---
# 05-code-core.md, 06-outreach.md and 07-live-state-and-hive.md are uploaded as file
# sources (not Drive-linked, because `notebooklm source add` cannot create google_drive
# type sources for plain .md files — only Docs/Slides/Sheets/PDF). When their content
# changed (we got past the snapshot diff above), refresh each by deleting all existing
# copies and re-adding.
# This is NON-BLOCKING: any notebooklm failure logs a warning and the script still
# exits 0 — the Drive export gate is never broken by NotebookLM.
STATIC_SOURCES=(05-code-core.md 06-outreach.md 07-live-state-and-hive.md)
[ -f "$OUT/08-gbrain-memory.md" ] && STATIC_SOURCES+=(08-gbrain-memory.md)
if [ -x "$NLM" ]; then
  for src in "${STATIC_SOURCES[@]}"; do
    echo "$(stamp) $src changed — refreshing static NotebookLM source (non-blocking)" >> "$LOG"
    OLD_IDS=$("$NLM" source list -n "$NOTEBOOK_ID" --json 2>>"$LOG" \
      | python3 -c "import json,sys
try:
    d=json.load(sys.stdin)
    for s in d.get('sources',[]):
        if s.get('title')=='$src':
            print(s['id'])
except: pass")
    DEL_OK=true
    for old_id in $OLD_IDS; do
      "$NLM" source delete "$old_id" -n "$NOTEBOOK_ID" --yes >> "$LOG" 2>&1 || DEL_OK=false
    done
    if [ "$DEL_OK" = true ] && "$NLM" source add --type file --title "$src" "$OUT/$src" -n "$NOTEBOOK_ID" >> "$LOG" 2>&1; then
      echo "$(stamp) $src NotebookLM source refreshed OK (deleted $(echo "$OLD_IDS" | grep -c . || true) old copies)" >> "$LOG"
    else
      echo "$(stamp) WARNING: notebooklm refresh of $src FAILED — Drive export unaffected, will retry next changed push" >> "$LOG"
    fi
  done
elif [ ! -x "$NLM" ]; then
  echo "$(stamp) WARNING: notebooklm CLI not found at $NLM — static source refresh skipped" >> "$LOG"
fi

# --- T-161: post-push source health line (visibility in the log) ---
if [ -x "$NLM" ]; then
  echo "$(stamp) notebook source health: $("$NLM" source list -n "$NOTEBOOK_ID" --json 2>>"$LOG" \
    | python3 -c 'import json,sys
try:
    d=json.load(sys.stdin)
    srcs=d.get("sources",[])
    ready=sum(1 for s in srcs if s.get("status")=="ready")
    degraded=sum(1 for s in srcs if s.get("is_drive_degraded"))
    print(f"{len(srcs)} sources, {ready} ready, {degraded} drive-degraded")
except Exception as e:
    print(f"health parse error: {e}")')" >> "$LOG"
fi

echo "$(stamp) === run end ===" >> "$LOG"
