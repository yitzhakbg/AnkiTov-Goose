# memory/global — goose global memory mirror

Mirror of `~/.config/goose/memory/*.txt` (goose's builtin global memory categories),
refreshed 2026-12-30.

**gbrain migration (2026-12-22):** ~44 memory categories were migrated to gbrain, the
user's shared knowledge brain (local Postgres + Ollama embeddings, MCP on the Mac).
Migrated categories live in gbrain as entities under the convention `goose-mem/<category>`
(and bare `<category>`); recall them via gbrain `recall`/`search` instead of reading files.
The keeper categories still injected by goose remain as files here and in
`~/.config/goose/memory/`. Pre-migration files pruned from this mirror on 2026-12-30 are in
`../archive/2026-12-30-pre-gbrain-prune/` (their full pre-2026-11-16 history is in
`../archive/2026-11-16-pre-prune/`). Note: those files still exist in the live
`~/.config/goose/memory/` — this mirror archives them; live cleanup is a separate decision.