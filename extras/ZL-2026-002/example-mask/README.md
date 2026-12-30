# Example: hide secret values in what the agent sees

**Experimental.** This is a working illustration for developers to read, try and adapt. It isn't a product, it has known gaps, and it comes without support or warranty. MIT licence, see `LICENSE`. To build one that fits your own setup, start from `../SPECIFICATION.md` and `../SEED-PROMPT.md`.

`secret-mask.py` is a hook for Claude Code: a small program that the agent runs around each tool call. It reads the secrets files in your project, and replaces their values in whatever a command or file read returns, before the agent and the transcript get it:

```
export NODE_ENV='development'
export CATALOG_DB_URL='postgres://librarian:[secret-hidden]@10.20.0.5:7421/catalog'
```

It goes by names and shapes, so it also hides some things that aren't secret.

The agent still sees which settings exist, the user, the host and the port. It changes no command and writes no file. It needs Python 3 on macOS or Linux and nothing else. It works with Claude Code only. For Codex and other agents, start from the specification and the seed prompt.

## What was tested

On 2026-12-30, on macOS with Claude Code 2.1.358 and Python 3.12, with made-up secrets:

- `test_mask.py`: 284 of 284 cases.
- Six live runs, two different questions: the password was in no transcript, and the agent could still say what the file holds. The hook hid a value in five of them. In the sixth, the agent never displayed it.
- One live run with a copy slowed down on purpose: the output was withheld for the shell, the file reader, search, edit and write.

The details are in `../reproduction/RESULTS.md`.

## Try it

1. Read `secret-mask.py`. Then run the tests in this folder. They use a temporary folder.

   ```
   python3 test_mask.py
   ```

2. Copy the program into place:

   ```
   mkdir -p ~/.claude/hooks && cp secret-mask.py ~/.claude/hooks/
   ```

3. Pick one project to try it on. If the project has no `.claude/settings.local.json` yet, create it with this content. If it has one, merge the three entries into its `hooks` part, and keep what's there. Use this file and not `settings.json`, which teams share: for anyone who doesn't have the program, these entries would block every shell command and edit. If you create the file by hand, make sure that git ignores it: `git check-ignore .claude/settings.local.json` has to print its name. If it doesn't, add it to `.gitignore`.

   ```
   {
     "hooks": {
       "PreToolUse": [
         { "matcher": "Bash|Write|Edit|MultiEdit|NotebookEdit",
           "hooks": [ { "type": "command", "command": "python3 -I -S \"$HOME/.claude/hooks/secret-mask.py\"", "timeout": 20 } ] }
       ],
       "PostToolUse": [
         { "matcher": "Bash|Read|Grep|Edit|Write",
           "hooks": [ { "type": "command", "command": "python3 -I -S \"$HOME/.claude/hooks/secret-mask.py\"", "timeout": 20 } ] }
       ],
       "PostToolUseFailure": [
         { "matcher": "Bash",
           "hooks": [ { "type": "command", "command": "python3 -I -S \"$HOME/.claude/hooks/secret-mask.py\"", "timeout": 20 } ] }
       ]
     }
   }
   ```

4. Test it with a made-up password, as described in section B of `advisories/ZL-2026-002.md`. When you ask the agent to run `cat env.sh`, "[secret-hidden]" has to appear in place of the password. If it doesn't, the hook isn't running: check the path in the settings, and start a new session.

To remove it, take the three entries out first, and then delete the program. The other way round, the agent can't run commands or edit files.

## What gets past it

**Places it doesn't cover**

- **Commands that fail.** Claude Code doesn't let a hook change the output of a failed command. You get a warning, and the value stays in the transcript.
- **Files that Claude Code writes itself:** the full copy of very long output, the output of background commands, and the copies of files from before an edit, in `~/.claude/file-history`. Telemetry, if you've switched it on, records the original output too.
- **Files you mention with "@"** in your message. They're added without a tool call, so no hook sees them.
- **Tools it isn't connected to,** such as connected services (MCP servers) and background monitors. Only the tools in the settings above are covered.
- **Its own absence.** If the hook is stopped from outside, or Python is missing, the output passes unchanged. If only the program file is missing, shell commands and edits are blocked.

A better design for the shell exists. Claude Code has a setting, `CLAUDE_CODE_SHELL_PREFIX`, that passes every shell command through a program of yours, which can filter the output before Claude Code stores it. An agent that built its own tool from the seed prompt used it, and in its tests failed, long and background commands were covered too. This example doesn't use it. If you build your own, start there, and read the documentation of the setting first: the same program is also put in front of hooks, the status line and local connected services (MCP servers), so it mustn't delay or change what those send.

**Secrets it doesn't recognise**

- **Files in folders it skips:** `node_modules`, `.git`, `.venv`, `venv`, `site-packages`, `__pycache__`, `.cache`, `dist`, `build` and `target`, unless the command or the output names the file.
- **Files outside the project,** when the command names only a parent folder, as in `find .. -name .env`, or a wildcard for a folder, a path with a variable or a path with spaces.
- **Very many or very large files.** It looks for secrets files for 1.5 seconds and stops at about 300 of them, and it skips files over 1 MB. It tells you when that happens.
- **Files with other names.** It goes by names such as `.env`, `env.sh`, `*.pem` or anything with "secret" in it. It doesn't know `docker-compose.yaml`, `application.yml`, `settings.py`, `config.json`, `terraform.tfstate` and many others. The list is at the top of the program: adapt it.
- **Secrets that come from elsewhere,** such as cloud command-line tools, other machines and old values in a diff. It catches private keys, passwords in addresses, `NAME=value` in capitals with a name like PASSWORD or TOKEN, and the token shapes in the `SHAPES` list.
- **Layouts it misreads:** a name and its value on two lines, tables on one line, escaped quotes, a password inside a longer connection string, files that aren't UTF-8.
- **Changed forms:** values that are cut off, wrapped over two lines, written in capitals, or encoded together with something else, as in a Basic authorization header. Values under 8 characters are hidden only beside their name.
- **Anyone who wants to get round it.** It's made for accidents.

These are the gaps that I know of. Each review found new ones, so expect more.

**What it does too much**

- It can hide ordinary words that happen to be the value of a setting with a secret-sounding name, and long values with letters and digits, such as host or service names, that stand in a secrets file. It hides them wherever they occur.
- A very large secrets file, with tens of thousands of values, adds a second or more to every call.
- It refuses commands that print a stored token, such as `gh auth token`, and with them some harmless ones, such as a commit message with a line that starts with those words.
- It refuses to write "[secret-hidden]" into any file, because that would sooner or later replace a real value. Editing this example with the agent is awkward for that reason.
