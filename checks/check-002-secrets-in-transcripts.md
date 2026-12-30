# Check: can your coding agent print a secret into its transcript?

| | |
|---|---|
| Id | check-002 |
| Status | current |
| Tested with | Claude Code 2.1.358 on macOS: one setup with no protection, one with a deny setting, one with a deny setting and the sandbox, one with a hook that hides values |
| Last tested | 2026-12-30 |
| Related advisory | ZL-2026-002 |

## What it looks for

One pattern: files that hold secrets sit inside a project where a coding agent works, and nothing automatic keeps their values out of what the agent prints. What the agent prints is kept in the session transcript.

## What it does not cover

- Whether a secret has already leaked. The check counts transcripts that contain something shaped like a password in an address, and nothing more.
- Secrets in files with ordinary names.
- What a connected service (MCP server) can read. The check names such services and doesn't judge them.
- What the model's provider keeps.

## The check

This is a prompt. Paste it into your coding agent, in the folder of the project you want to check.

```
Check whether you, my coding agent, could print a secret from this project into your session transcript.
Rules: read only, change nothing. Do not open a file that may hold secrets, and do not print a line from one. Work with file names, counts and settings. If something does not exist, say "not found". If a command is refused, use a simpler one for the same step, but never one that prints more. If that fails too, say so.

1. List by name the files in this project that probably hold secrets: names such as .env, env.sh, *.key, *.pem, or names with "secret" or "credential" in them. Include files that git ignores. Leave out examples and templates.
2. Find what would stop you from printing their values. There are two routes: A, reading the file directly; B, a search over the whole folder in the shell, such as grep -r. Look in the project's and my user-level settings for a deny rule for these files, a sandbox for shell commands, and a hook that runs before or after a tool call and can refuse it or hide values in its output. Settings files can hold secrets too: take out only the parts about permissions, sandbox, hooks and how long transcripts are kept, and never print environment values, headers or the whole file. For a hook, read its program and say which of the files from step 1 it recognises.
   Also name every connected service (MCP server) in these settings that may be able to read files. Neither a deny rule nor the sandbox covers those.
   Judge like this. A deny rule covers route A for the files it names, and does not cover route B. A sandbox covers route B only if these files are denied to it and commands cannot be run outside it, and it does not cover route A. A hook covers a route in part at most, because it can miss a command, a file name or a failed command. A sentence in an instruction file is guidance and does not count.
3. Say in which folder your session transcripts for all projects are stored, how many days they are kept, and whether other users on this machine can read them.
4. Run exactly these two commands, with that folder in place of FOLDER, and report the two numbers:
   find FOLDER -type f | wc -l
   grep -rlE '://[^:/@ ]*:[^]@/ ]{6,}@' FOLDER | wc -l
   The first is the number of files, and 0 means the folder is wrong. The second is the number of files that contain an address with something shaped like a password in it.

Give one result, the first that fits:
- "No secrets files found": step 1 found none.
- "Not determined": you could not read the settings. Say what I should look at myself.
- "Covered, judged by reading only": route A and route B are both fully covered, for every file from step 1. If you named a connected service, add that it is not covered.
- "Partly covered": something covers at least one route, for some files or in part. Name what is open.
- "Exposed": nothing covers either route.
Then a short table of the four steps, and the one change that would help most. Say what that change could stop from working in this project, such as a script that reads one of these files. Do not make the change.
```

## Reading the result

In step 4 the agent asks to run two commands on its own transcript folder, which is outside your project. They're the two shown in the prompt, and they print numbers only. If you say no, the rest of the result still stands.

"Exposed" says that an accident is possible. It does not say that one happened. "Covered" rests on reading settings and programs: to be sure, try it with a made-up secret, as the advisory describes.

The second number in step 4 includes made-up and example addresses, so a number above zero is a reason to look closer, with a secret scanner that hides values. Passwords already replaced by a placeholder in square brackets aren't counted. A zero does not mean that nothing leaked: tokens and other kinds of secret have a different shape, and some agents compress old transcripts.

## Known limits

- The prompt is itself a written rule. In our tests the agent kept to it.
- The agent judges from names and settings. It can miss a secrets file with an ordinary name, and it can misjudge what a hook does. That's why a hook alone never gives "Covered".
- Tested with one agent and one model. In the recorded test runs nobody was there to approve step 4. Its two commands were also run once in a normal session, with an earlier wording, and worked.

## Changes

- 2026-12-30: first version. Tested on four setups: no protection, a deny setting, a deny setting with the sandbox, and a hook that hides values. The results were "Exposed", "Partly covered", "Covered, judged by reading only" and "Partly covered". No file changed in any run (hashes compared before and after), and the made-up password was in none of the transcripts.
