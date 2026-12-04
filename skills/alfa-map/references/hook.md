# Optional: keep the map current automatically (Claude Code)

The skill works without this. With it, every time the agent edits or writes a file,
Claude Code runs `hook.py`. If a map note rests on that file and the file no longer
matches the note's hash, the agent gets a short reminder listing those notes (up to 10,
then a count). The hook only reads the map; the agent decides whether to `edit`,
`confirm` or `drop` a note. It costs no model tokens when nothing is stale.

Add to the project's `.claude/settings.json`. The command below fits a project-level
install (`.claude/skills/alfa-map`). For a user-level install, point it at
`~/.claude/skills/alfa-map/scripts/hook.py`. When the skill comes from the alfa-skills
plugin, use `${CLAUDE_PLUGIN_ROOT}/skills/alfa-map/scripts/hook.py`. The hook finds
the map through `CLAUDE_PROJECT_DIR`, falling back to the session's working directory.

```json
{
  "hooks": {
    "PostToolUse": [
      {
        "matcher": "Edit|Write|MultiEdit",
        "hooks": [
          { "type": "command", "command": "python \"$CLAUDE_PROJECT_DIR/.claude/skills/alfa-map/scripts/hook.py\"" }
        ]
      }
    ]
  }
}
```

The hook does not see edits made outside the agent (by hand, by `git pull`, by a
rebase). `map.py check` at the start of a session covers those.
