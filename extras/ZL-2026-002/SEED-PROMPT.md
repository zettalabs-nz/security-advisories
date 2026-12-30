# Seed prompt: build your own

Paste the prompt below into your coding agent, in a new empty folder, together with `SPECIFICATION.md`. It asks about your setup first, and then builds and tests a tool for it. Read what it built before you switch it on.

It works with made-up secrets only. Don't start it in a folder that holds real ones.

```
Build a small tool that keeps secret values out of what you, my coding agent, see and store, and still lets you see which settings a file holds. The requirements and acceptance cases are in SPECIFICATION.md in this folder. Read it first.

Rules for this work:
- Use made-up secrets only, in test folders under this one. Do not open, list or search my real secrets files or my existing transcripts. One exception: you may count the files that contain a made-up secret of yours, without showing any line.
- Do not change my settings and do not install anything. At the end, give me the exact steps and let me do it.
- Say what you tested and what you did not. If a requirement cannot be met with this agent, say so plainly.

Step 1. Ask me these questions in one message, and wait for my answers:
- Which coding agents do I use, on which operating systems, and do they run unattended?
- What kinds of secrets files are in my projects? File names and formats only, never contents.
- Which tools can print them: shell, file reader, search, connected services, other machines, containers?
- Which files does the agent need to understand, and which can be blocked completely?
- Which language should the tool be in, and what may it depend on?

Step 2. Read the current documentation of my agent and find out: can a hook or plugin replace a tool's output before you see it and before it is stored? Which tools and which cases does that leave out, such as failed commands, very long output, background commands, and files I mention in a message? Can all shell commands be passed through a program instead (in Claude Code: CLAUDE_CODE_SHELL_PREFIX)? Where does the agent store output? Do not plan to rewrite commands in a hook: that can bypass permission rules. Prove each answer with a tiny experiment and a made-up secret. If output cannot be replaced, tell me, and propose the best alternative: a complete block for some files, and a command that lists names only for the others.

Step 3. Show me the design on half a page: what is hidden, what gets through, and what happens when it fails. Wait for my yes.

Step 4. Write the tests first, from the acceptance cases, with the file types I named. Run them and see them fail. Then write the tool and run them again. Start with the shell and the file reader and the file types I named. Leave out whatever would double its size, and list it as a gap.

Step 5. Test it in a real session of my agent, in a test project with its own settings file: ask which credentials the project uses, search for a port number that is on the same line as a password, and include a command that fails, one with very long output and one in the background. Check that each step really ran. Then search everything the agent stored for the made-up secret, and give me the counts. Do the same once with the tool switched off, so that we know the test can find a leak.

Step 6. Have it attacked. Start a fresh agent that has not seen this conversation, give it the tool and SPECIFICATION.md, and ask it to get a made-up secret into the output, to make the tool damage a file, and to make it hang. If you cannot start one, write the prompt and I will run it in a new session. Fix what it finds, add each finding to the tests, and repeat once with another fresh agent.

Step 7. Give me: the tool, the tests, a short README with what gets past it, the steps to install it in one project first, and the steps to remove it.
```

## What to expect

- I tried it once, on 2026-12-29, with Claude Code on macOS and made-up secrets. The agent asked its questions, tested what its hooks can do, and built a tool of about 570 lines with 44 tests. Over a session of 12 steps, the agent stored 41 copies of the secrets without the tool and none with it. Its first 27 tests passed, and a fresh agent then found 15 faults. Most were fixed, some remain, and nobody has reviewed the fixes. The prompt above has since been changed with what that trial showed, and hasn't been run again.
- The first version will have holes that its own tests don't show. In my own work, a fresh reviewer found some in every round. Step 6 is the one to keep.
- An agent update can change how hooks work. Run the tests, and the live test in step 5, again after an update.
