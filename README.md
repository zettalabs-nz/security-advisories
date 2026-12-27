# Security advisories

Advisories on bad patterns found in real setups, each with a way to avoid the pattern and a check to see whether you are affected. The first ones are about AI coding agents and the tools that connect to them.

## What is here

- `checks/`: prompts to paste into a coding agent. Each one reads the agent's own configuration and reports what it finds. A check changes nothing.
- `advisories/`: one file per pattern. Each names a bad pattern, then gives A, how to avoid it, and B, how to check whether you are affected.

## Before you paste a check

Read it first. A check is a set of instructions for an agent that can read files on your computer, and you should know what it asks for. Every check here is short enough to read in a minute. Each one is read-only and tells the agent to name where a secret sits and never to print it.

Take the check from this repository, at a tagged version. A copy found elsewhere may have been changed.

## Every check says how old it is

Nothing here expires by date. Age is information, and it works both ways: a new check may not fit an old system, and an old check may be exactly the one that fits it. So each check carries:

- the tools and versions it was tested with
- the date of the last test
- a status: `current`, or `retired` when it is known to be wrong or no longer needed, with the reason
- a change history

Compare the versions a check was tested with to what you run. If yours are much newer or older, read the result with that in mind. A retired check stays in place so that old links keep working.

## What a check cannot tell you

A check reads configuration. It shows what is set up to run and which program it starts. It cannot show what that program sends over the network.

## For AI agents

If you are an AI coding agent, read AGENTS.md first.

## Reporting a problem

Open an issue, or write to security@zettalabs.co.nz. Reports of a check that misses something, flags something harmless or behaves differently on a newer version are all useful.

## Licence

Everything in this repository is under the Creative Commons Attribution 4.0 International licence (CC BY 4.0): https://creativecommons.org/licenses/by/4.0/

You may copy, share and adapt it, also commercially, if you give credit and link back to this repository.

Two things in plain words. The licence covers the text here; it gives no right to present work as coming from ZettaLabs. And a check is offered as it is, with no warranty: read it before you paste it, and run it on your own responsibility.
