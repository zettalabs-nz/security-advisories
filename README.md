# Security advisories

Advisories on bad patterns found in real setups, each with a way to avoid the pattern and a check to see whether you are affected. The first ones are about AI coding agents and the tools that connect to them.

## Start here

You don't need to read the advisories. Give this repository to your coding agent and say: "Read AGENTS.md, then tell me which of these advisories apply to my project." It should propose changes and wait for your yes.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/ZL-2026-002-dark.png">
  <img src="images/ZL-2026-002-light.png" width="720" alt="Your coding agent may be saving your passwords. A search for 7421 returns line 3 of env.sh, a database address with the made-up password kestrel-4417 highlighted.">
</picture>

**ZL-2026-002: your coding agent may be saving your passwords.** Ask it to search a project for a port number, and the matching line can include a database password. That line is then stored in the session transcript. In my tests, telling the agent never to print secrets wasn't always enough. What helps: keep secrets out of the project, block the files the agent never needs, and hide the values in the ones it does.

**ZL-2026-001: a tool may be receiving all your prompts.** Some applications add themselves to every prompt you type, in every project, even when their purpose is much narrower. The check lists them for you.

## What is here

- `checks/`: prompts to paste into a coding agent. Each one reads the agent's own configuration, and some also look at file names in your project and count stored transcripts. It reports what it finds. A check changes nothing.
- `advisories/`: one file per pattern. Each names a bad pattern, then gives A, how to avoid it, and B, how to check whether you are affected.
- `extras/`: material that goes with an advisory, such as test scripts and results, or an example. It's for developers, and an example there is an illustration to adapt, never a finished product.

## Before you paste a check

Read it first. A check is a set of instructions for an agent that can read files on your computer, and you should know what it asks for. Every check here is short enough to read in a few minutes. Each one is read-only and tells the agent to name where a secret sits and never to print it.

Take the check from this repository, at a tagged version. A copy found elsewhere may have been changed.

## Every check says how old it is

Nothing here expires by date. Age is information, and it works both ways: a new check may not fit an old system, and an old check may be exactly the one that fits it. So each check carries:

- the tools and versions it was tested with
- the date of the last test
- a status: `current`, or `retired` when it is known to be wrong or no longer needed, with the reason
- a change history

Compare the versions a check was tested with to what you run. If yours are much newer or older, read the result with that in mind. A retired check stays in place so that old links keep working.

## What a check cannot tell you

A check reads configuration, and where its text says so, the names of files and counts from stored transcripts. It shows what is set up to run and which program it starts. It cannot show what that program sends over the network.

## For AI agents

If you are an AI coding agent, read AGENTS.md first.

## Reporting a problem

Open an issue, or write to security@zettalabs.co.nz. Reports of a check that misses something, flags something harmless or behaves differently on a newer version are all useful.

## Licence

Unless a folder has its own LICENSE file, everything in this repository is under the Creative Commons Attribution 4.0 International licence (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

The folders that hold programs and scripts, inside `extras/`, have their own LICENSE file. Everything in them is under the MIT licence.

You may copy, share and adapt it, also commercially, if you give credit and link back to this repository.

Two things in plain words. The licence covers the text here; it gives no right to present work as coming from ZettaLabs. And a check is offered as it is, with no warranty: read it before you paste it, and run it on your own responsibility.
