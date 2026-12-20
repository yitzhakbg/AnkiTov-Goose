#!/usr/bin/env python3
"""gbrain_memory.py — generate 08-gbrain-memory.md for the Gemini Notebook pipeline.

Reads ACTIVE facts (expired_at IS NULL AND superseded_by IS NULL) straight from
the local gbrain Postgres container and renders a compact, deterministic memory
digest that becomes the 9th AnkiTov Core notebook source. World-visible facts
come first (shareable layer); owner-private working facts follow (rl-bearing
decisions, gotchas, events) with credential-like strings masked.

Contract (consumed by ~/bin/ankitov-notebook-export.sh and notebooklm):
  - runs with NO arguments; writes 08-gbrain-memory.md atomically into this dir
  - updates MANIFEST.json outputs["08-gbrain-memory.md"] if MANIFEST exists
  - output is DETERMINISTIC for a given database state (no wall-clock stamp):
    the 30-min wrapper only pushes when the content actually changed
  - non-zero exit on DB/parse failure; the wrapper treats it non-blocking
"""

from __future__ import annotations

import hashlib
import json
import re
import subprocess
import sys
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT_NAME = "08-gbrain-memory.md"
MAX_BYTES = 120_000
RECENT_DAYS = 7

DOCKER = "docker"
CONTAINER = "gbrain-postgres"
DB_USER = "gbrain"
DB_NAME = "gbrain"

SQL = r"""
SELECT COALESCE(json_agg(row_to_json(t)), '[]'::json) FROM (
  SELECT id,
         visibility,
         kind,
         COALESCE(entity_slug, '') AS entity,
         COALESCE(source_id, '') AS source_id,
         to_char(COALESCE(valid_from, created_at) AT TIME ZONE 'UTC', 'YYYY-MM-DD') AS valid_date,
         to_char(created_at AT TIME ZONE 'UTC', 'YYYY-MM-DD') AS created_date,
         fact
  FROM facts
  WHERE expired_at IS NULL AND superseded_by IS NULL
  ORDER BY created_at DESC, id DESC
) t;
"""

# Credential-shaped strings get masked before anything leaves the DB.
SECRET_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\b(?:sk|pk)-(?:or-v1-)?[A-Za-z0-9_-]{4,}(?:\.\.\.[A-Za-z0-9]{2,8})?"), "[REDACTED_KEY]"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{8,}"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{10,}"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bxox[baprs]-[A-Za-z0-9-]{8,}"), "[REDACTED_TOKEN]"),
    (re.compile(r"\bAKIA[0-9A-Z]{12,}"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/=-]{10,}"), r"\1 [REDACTED]"),
    (
        re.compile(
            r"(?i)\b(password|passwd|api[_-]?key|secret|access[_-]?token|refresh[_-]?token|auth[_-]?token)\b"
            r"(\s*[:=]\s*)([\"']?)([^\s\"',;)]{6,})"
        ),
        r"\1\2\3[REDACTED]",
    ),
]


def mask(text: str) -> str:
    for pat, repl in SECRET_PATTERNS:
        text = pat.sub(repl, text)
    return text


def one_line(text: str, limit: int = 2400) -> str:
    flat = re.sub(r"\s+", " ", (text or "").strip())
    if len(flat) > limit:
        flat = flat[: limit - 1].rstrip() + "…"
    return mask(flat)


def fetch_facts() -> list[dict]:
    cmd = [
        DOCKER, "exec", CONTAINER,
        "psql", "-U", DB_USER, "-d", DB_NAME,
        "-At", "-c", SQL,
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if proc.returncode != 0:
        raise RuntimeError(f"psql failed ({proc.returncode}): {proc.stderr.strip()[:400]}")
    try:
        rows = json.loads(proc.stdout.strip() or "[]")
    except json.JSONDecodeError as e:
        raise RuntimeError(f"bad JSON from psql: {e}") from e
    if not isinstance(rows, list):
        raise RuntimeError("unexpected psql payload shape")
    return rows


def fact_line(row: dict) -> str:
    entity = row.get("entity") or ""
    who = f" ({entity})" if entity else ""
    return f"- [{row['kind']}] {row['valid_date']}{who}: {one_line(row['fact'])}"


def render(rows: list[dict]) -> str:
    world = [r for r in rows if r.get("visibility") == "world"]
    private = [r for r in rows if r.get("visibility") != "world"]
    kinds = Counter(r.get("kind", "fact") for r in rows)
    kind_summary = ", ".join(f"{k} {n}" for k, n in sorted(kinds.items(), key=lambda kv: (-kv[1], kv[0])))
    newest = max((r.get("created_date", "") for r in rows), default="")

    parts: list[str] = []
    parts.append(
        "# AnkiTov gbrain memory layer (08-gbrain-memory.md)\n"
        f"# Source: gbrain Postgres ({DB_NAME}) — ACTIVE facts only (not expired, not superseded).\n"
        f"# Snapshot: {len(rows)} active facts ({len(world)} world/shareable, {len(private)} private/owner-working); "
        f"newest recorded {newest or 'n/a'}.\n"
        f"# Kinds: {kind_summary}.\n"
        "# This is the durable memory layer that complements the specs/code/state files in the\n"
        "# other notebook sources. Entries are dated claims: prefer the newer entry when two\n"
        "# conflict. Excerpts are verbatim gbrain facts; credential-like strings are masked.\n"
    )

    now = datetime.now(timezone.utc)
    recent = []
    for r in rows:
        for key in ("created_date", "valid_date"):
            try:
                d = datetime.strptime(r.get(key, ""), "%Y-%m-%d").replace(tzinfo=timezone.utc)
            except ValueError:
                continue
            if (now - d).days <= RECENT_DAYS:
                recent.append(r)
                break

    if recent:
        parts.append(f"\n# RECENT MEMORY UPDATES (last {RECENT_DAYS} days)\n")
        for r in recent:
            vis = "world" if r.get("visibility") == "world" else "private"
            parts.append(f"- [{vis}] {fact_line(r)[2:]}\n")

    def section(title: str, items: list[dict], cap_remaining: int | None) -> tuple[str, int]:
        buf = [f"\n# {title}\n"]
        by_kind: dict[str, list[dict]] = {}
        for r in items:
            by_kind.setdefault(r.get("kind", "fact"), []).append(r)
        order = sorted(by_kind, key=lambda k: (-len(by_kind[k]), k))
        included = 0
        used = 0
        dropped = 0
        for kind in order:
            chunk = [f"\n## {kind} ({len(by_kind[kind])})\n"]
            for r in by_kind[kind]:
                line = fact_line(r) + "\n"
                if cap_remaining is not None and used + len(line.encode()) > cap_remaining:
                    dropped += 1
                    continue
                chunk.append(line)
                used += len(line.encode())
                included += 1
            if len(chunk) > 1:
                buf.extend(chunk)
        if dropped:
            buf.append(f"\n({dropped} older facts omitted to stay under the {MAX_BYTES}-byte digest cap.)\n")
        return "".join(buf), used

    header = "".join(parts)
    # World facts are the shareable layer and always travel in full; budget the rest.
    world_text, world_bytes = section(
        f"WORLD FACTS — shareable layer ({len(world)})",
        sorted(world, key=lambda r: (r.get("kind", ""), r.get("valid_date", "")), reverse=False),
        None,
    )
    body = header + world_text
    remaining = MAX_BYTES - len(body.encode())
    if remaining > 500:
        priv_text, _ = section(
            f"PRIVATE WORKING MEMORY — owner-only layer ({len(private)})",
            sorted(private, key=lambda r: r.get("created_date", ""), reverse=True),
            remaining,
        )
        body += priv_text
    else:
        body += "\n# PRIVATE WORKING MEMORY — omitted (digest cap reached)\n"
    return body


def update_manifest(name: str, content: str) -> None:
    manifest_path = HERE / "MANIFEST.json"
    if not manifest_path.exists():
        return
    try:
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
    except Exception:
        manifest = {}
    outputs = manifest.setdefault("outputs", {})
    sha = hashlib.sha256(content.encode("utf-8")).hexdigest()
    old = outputs.get(name, {}).get("sha256")
    outputs[name] = {"sha256": sha, "bytes": len(content.encode("utf-8"))}
    manifest["generated_at"] = datetime.now(timezone.utc).isoformat()
    manifest_path.write_text(json.dumps(manifest, indent=2) + "\n", encoding="utf-8")
    if old is None:
        print(f"DIFF {name}: new output (no previous hash)", file=sys.stderr)
    elif old != sha:
        print(f"DIFF {name}: {old[:12]} -> {sha[:12]}", file=sys.stderr)


def main() -> int:
    try:
        rows = fetch_facts()
    except Exception as e:
        print(f"gbrain_memory: FAILED — {e}", file=sys.stderr)
        return 1
    if not rows:
        print("gbrain_memory: no active facts returned — refusing to write empty digest", file=sys.stderr)
        return 1
    content = render(rows)
    out_path = HERE / OUT_NAME
    tmp_path = HERE / f".{OUT_NAME}.tmp"
    tmp_path.write_text(content, encoding="utf-8")
    tmp_path.replace(out_path)
    update_manifest(OUT_NAME, content)
    print(f"gbrain_memory: {len(rows)} facts, {len(content.encode('utf-8'))} bytes", file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
