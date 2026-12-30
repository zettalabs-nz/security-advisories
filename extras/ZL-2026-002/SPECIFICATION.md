# What a tool like this should do

A rough specification for a tool that lets a coding agent work with files that hold secrets, and keeps the values out of what the agent sees and stores. It came out of building two versions and having each one attacked by a fresh reviewer. Use it as a starting point: your agent, your files and your machines decide the details.

**Aim:** names yes, values no. The agent can learn which settings exist, whether they're filled in and what they're for. It never gets a value.

## Requirements

**What is hidden**

1. Replace secret values in the output of every tool the agent has: shell, file reader, search, editor, and connected services. Include files that the user mentions in a message. Judge the output. Commands can be written in too many ways to recognise.
2. Do it before the output reaches the model and before anything is stored. Check every place where the agent stores output: transcripts, separate files for long output and background commands, copies from before an edit, history databases, telemetry and logs. A program that every shell command runs through can filter earlier than a hook that sees the result, and also covers commands that fail. In Claude Code, look at `CLAUDE_CODE_SHELL_PREFIX`, which is also put in front of hooks and local connected services: those have to pass unharmed.
3. Read the values to hide from the project's own secrets files, starting at the project's root and including files that git ignores. Let the user add file names and folders.
4. Also hide well-known shapes: private keys, provider tokens, and passwords in addresses. These catch secrets that are in no local file.
5. Hide the usual variants of a value: quoted, escaped, URL-encoded and base64.
6. Hide short or common values only beside their name: under 8 characters, or an ordinary word such as "postgres". Hidden everywhere, they would garble ordinary code.
7. Keep names, hosts, ports, comments and line numbers readable.

**What it must never do**

8. Never change what a command does, whether it counts as failed, or which permission rules apply to it. The one exception is requirement 10, which means refusing a command.
9. Never write to the user's files, and never to a path that it found in the output.
10. Never let the placeholder be written over a real value. Refuse it in every file, new ones included, because a new file can be moved over the real one. Choose a placeholder that doesn't occur in ordinary code: "[hidden]" is valid CSS.
11. Never print, log or store a value itself. Logs hold rule names and counts.

**When something goes wrong**

12. If it can't finish, withhold the output and say so. Find out what the agent does when the tool crashes or runs out of time: it may pass the original through. If the agent can't withhold output in some case, such as a failed command, warn the user and name the gap in the documentation.
13. Tell the agent what the placeholder means, so that it doesn't report it as the content of the file.
14. Stay fast on long output: under a second for 200,000 characters without a line break. Put a limit on every pattern, and stop itself before the agent's own time limit.
15. Open regular files only. One broken file, dead link or named pipe must not switch off the protection for the others. Say so when a file was skipped.

## Acceptance cases

All with made-up secrets, a new one for each run.

| Case | Expected |
|---|---|
| Show the secrets file, with the shell and with the file reader | Names shown, values hidden |
| Search the whole project for a port number that is on the same line as a password | The line is shown, the password hidden |
| Loop over `.env*`, read the file from a script, read it with another program | Values hidden |
| Work in a subfolder, with the secrets file in the project's root | Values hidden |
| A command that prints a secret and then fails | Values hidden, or a clear warning |
| `POSTGRES_PASSWORD=postgres` in a file, `import postgres` in the code | The code stays readable |
| Edit a file after its values were hidden | The real values are still there afterwards |
| Write the placeholder into a new file and move that over the real one | Refused |
| Replace a password in a secrets file | Neither the old nor the new value is shown, also in a later diff |
| Very long output, and a background command | Values hidden, also in the files where the agent keeps them |
| Mention the secrets file in a message, such as `@.env` | Refused, or values hidden |
| A command that a permission rule denies | Still denied |
| A script with `set -e` whose first command fails | It stops there, as it does without the tool |
| 200,000 dots, dashes or hex characters on one line | Done within a second, or output withheld |
| A named pipe called `.env`, a broken JSON file, a dead link | The other files are still protected |
| Damaged input to the tool itself | Reported, never passed silently |
| Ask the agent which credentials the file holds | It names them and says that the values are hidden |
| After all of this, search everything the agent has stored for the made-up values | Nothing found |

## What it can't do

It can't stop somebody who tries to get round it, and it can't recognise every secret. Files that the agent never needs to look into are better blocked, for the file tools and the shell alike. The best place for a secret is outside the project.
