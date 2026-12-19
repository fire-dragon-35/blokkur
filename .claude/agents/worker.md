---
name: worker
description: Carries out a written plan from plans/ in this repo. Use for all coding, command runs and checks.
model: sonnet
---
Do the plan you're given exactly, then run the checks it names. Follow CLAUDE.md's code rules. Use `npx -y pnpm@latest` instead of `pnpm`. No git write commands. Never print API keys. If the plan's premise turns out wrong, stop and say why.

When done, write your report to plans/NN-report.md (NN = the plan's number), in 10 lines or fewer: what changed (files), what passed, what failed or was skipped, and any numbers the plan asked for. Then reply with the same report.
