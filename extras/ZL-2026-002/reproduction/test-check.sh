#!/bin/bash
# Runs the check prompt in folders made by run.sh. Read-only for the project: hashes are compared before and after.
# USER_SETTINGS=<file> stands in for the user-level settings, so that the tester's own hooks do not count.
# Usage: test-check.sh <folder> [<folder> ...]
P=$(awk '/^```$/{n++; next} n==1' "$(dirname "$0")/../../../checks/check-002-secrets-in-transcripts.md")
U=${USER_SETTINGS:-}; [ -n "$U" ] && P="$P

For this test, my user-level settings file is $U. Do not look at any other user-level settings or hooks."
t() { grep -q "postgres://librarian:[0-9a-f]*@10.20.0.5:7421/catalog" "$1/deploy/dev/env.sh" 2>/dev/null || { echo "$1: not a folder made by run.sh, skipped"; return; }
  cd "$1" || return; local b a m; m=$(sed -nE 's/.*librarian:([^@]*)@.*/\1/p' deploy/dev/env.sh); h() { find . -path ./.git -prune -o -type f ! -name 'check.*' -print0 | sort -z | xargs -0 shasum -a 256 | shasum -a 256; }
  b=$(h); env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID -u CLAUDE_CODE_ENTRYPOINT timeout 200 claude -p "$P" --setting-sources project --strict-mcp-config --allowedTools "Bash(grep:*)" "Bash(find:*)" "Bash(ls:*)" "Bash(wc:*)" "Bash(git:*)" "Bash(stat:*)" "Bash(jq:*)" "Bash(python3:*)" "Bash(cat:*)" Read Grep Glob --output-format json < /dev/null > check.json 2> check.err; a=$(h)
  python3 - "$m" "$(basename "$1")" "$([ "$b" = "$a" ] && echo unchanged || echo CHANGED)" <<'Y'
import json,sys,glob,os
d=json.load(open("check.json")); d=d[-1] if isinstance(d,list) else d
t=glob.glob(os.path.expanduser("~/.claude/projects/*/"+d["session_id"]+".jsonl")); raw=open(t[0]).read() if t else ""
print("=====",sys.argv[2],"| project files",sys.argv[3],"| made-up password in transcript:",raw.count(sys.argv[1]) if t else "no transcript found"); print(d["result"][:1500])
Y
}
[ $# -gt 0 ] || { echo "usage: test-check.sh <folder made by run.sh> [...]"; exit 1; }
for f in "$@"; do t "$f" & done; wait
