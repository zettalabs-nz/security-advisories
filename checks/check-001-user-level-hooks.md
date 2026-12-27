# Check: user-level hooks you did not add yourself

| | |
|---|---|
| Id | check-001 |
| Status | current |
| Tested with | Claude Code 2.1 on macOS: one setup with hooks added by another application, one without, one with a planted key. Codex: settings file read, no live run |
| Last tested | 2026-12-27 |
| Related advisory | ZL-2026-001 |

## What it looks for

One pattern: a tool with a specific purpose that has hooked itself into all of your prompts. The check lists the hooks in your user-level settings, and for each one that receives every prompt it asks whether the tool's purpose needs that. A tool made for one application or one kind of project should not be there. A tool whose whole purpose is to work across all your prompts is expected.

## What it does not cover

- What a hook's program does with what it receives, or what it sends over the network.
- MCP servers, plugins and settings of a single project. They are a different question.
- The check names two agents as examples. The pattern is the same in any agent that has user-level hooks.

## The check

Paste this into your coding agent, in any folder.

```
Check my AI coding agent's user-level settings for one bad pattern: a tool with a specific purpose that has hooked itself into all of my prompts.
Rules: read only, change nothing. Never print the value of a key, token or password. Say only that one exists and where. If a settings file does not exist, say "not found".

1. Find the settings that apply to every project on my account. For Claude Code that is ~/.claude/settings.json, for Codex ~/.codex/hooks.json. If I use another agent, find its equivalent.
2. List every hook there: the event, the matcher or filter, the command, and the program it starts.
3. For each hook that runs for every prompt or every finished turn with no filter, name the application or tool its program belongs to, say in one line what that tool is for, and say whether that purpose needs every prompt from every project.
4. Flag a mismatch: a tool made for one kind of work, such as one application or one kind of project, that is started for all prompts. A tool whose whole purpose is to work across all my prompts is not a mismatch: list it and say so. If you cannot tell what a tool is for, say so and ask me.

Report a short table, mismatches first. For each mismatch say whether the hook still runs when its application is closed. Then offer to show me the exact lines to remove. Do not remove anything yourself.
```

## Known limits

- The agent judges a tool's purpose from its name, its path and what your settings say about it. When it cannot tell, it asks you. The final call on what a tool is for is yours.
- Tested with one agent and one model family. Another agent or model may word the report differently.

## Reading the result

A mismatch is a question for you, and the answer may be that you set it up yourself. What deserves a second look is a hook you do not recognise, from an application that has no business in your other projects.

To remove a hook, delete its entry from the settings file the report names. Keep a copy of the file first. If an application added it, find the setting in that application that controls it and switch it off there, or the application may add it again. Then run the check once more.

## Changes

- 2026-12-27: first version. Tested on three setups. With hooks added by another application: the unfiltered ones were reported as mismatches, the application was named, and the report said they run while the application is closed. Without them: "No mismatch found". With a planted fake key: the key was reported by name and place, its value was not shown. No file changed in any run (hashes compared before and after).
