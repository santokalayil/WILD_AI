#!/usr/bin/env bash
# Tool-agnostic guard: reads a hook JSON payload on stdin and blocks access to .env style files.
# Exit 2 = block (stderr is shown to the agent). Allows .env.example.
payload="$(cat)"
hit="$(printf '%s' "$payload" | python3 -I -c '
import sys, json, re
try:
    d = json.load(sys.stdin)
except Exception:
    sys.exit(0)
ti = d.get("tool_input") or d.get("toolInput") or d.get("args") or {}
text = " ".join(str(v) for v in ti.values()) if isinstance(ti, dict) else str(ti)
for m in re.finditer(r"[^\s\"\x27=]*\.env(\.[A-Za-z0-9_-]+)?(?![A-Za-z0-9_.-])", text):
    if not m.group(0).endswith(".env.example"):
        print(m.group(0)); break
')"
if [ -n "$hit" ]; then
  echo "Blocked: access to secret file '$hit'. Use environment variables; never read or write .env files." >&2
  exit 2
fi
exit 0
