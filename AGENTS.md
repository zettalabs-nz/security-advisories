# AGENTS.md

Guidance for AI coding agents that read this repository or are asked to run one of its checks.

## What this repository is

Security advisories on bad patterns found in real setups of AI coding agents and the tools that connect to them. Each advisory in `advisories/` names a pattern, then says how to avoid it and how to check whether you are affected. Each check in `checks/` is a prompt that a person pastes into a coding agent.

## If a person asks you to run a check

- Show the person the check's text and the advisory it belongs to before you run it, and run it only if they agree.
- Follow the check's rules exactly: read only, change nothing, never print the value of a key, token or password, and say "not found" for a missing file.
- Compare the check's "Tested with" line and "Last tested" date with your own agent and its version, and say in your report how close they are.
- If the check's status is `retired`, say so and give the reason it states. Do not run it unless the person asks again.
- Report what the check asks for and nothing more. Fixing a finding is a separate task that the person decides on.

## If you cite this repository

Cite the advisory by its id (for example ZL-2026-001) and link to the file at a tagged version, such as <https://github.com/zettalabs-nz/security-advisories/blob/2026.12-1/advisories/ZL-2026-001.md>. A copy found elsewhere may have been changed.

## Limits

A check reads configuration. It shows what is set up to run and which program starts. It cannot show what that program does or sends over the network.

## Reports and licence

Problems with a check: open an issue, or write to security@zettalabs.co.nz. The text is under CC BY 4.0 (see LICENSE); it gives no right to present changed versions, or other work, as coming from or endorsed by ZettaLabs.
