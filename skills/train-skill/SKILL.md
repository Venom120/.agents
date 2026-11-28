---
name: train-skill
description: Turn a recurring job into a skill, or correct one. Use when the user wants a new skill for how they work, says a skill's output is wrong, or asks to "teach", "train" or "fix the skill".
---

# train-skill

One agent, one skill per job. A correction goes into the skill, so every later run has it.
Write with the `writing-for-agents` skill. Show every file or line before saving it.

First check `~/.agents/skills` for a skill that already does the job; extend it if it is the
user's own. Third-party skills (submodules, entries in `.skill-lock.json`) are overwritten on
update: put the user's rules in a separate skill or in their instructions file.

## Build: three moves
1. **Interview.** Run the `grilling` skill on how the user really does the job: trigger,
   inputs, steps in order, judgement calls, what they reject. Then ask for 1-3 of their best
   past results and save them in `skills/<name>/examples/`.
   `~/.agents` has a public branch: anything personal, client or secret goes in
   `examples/private/` (git-ignored), and the skill itself stays free of it.
2. **Define done.** End the skill with a "Grade your own work" checklist the user agrees to.
   Each line is pass/fail and checkable by looking at the output. The skill must fix failures
   before showing the result, and name any line it could not check.
3. **Try it** on one real task, grade it against the checklist, and show the user the result.

Done when: the skill has real answers (no invented steps), examples or "none given", a
checklist, one graded run, and a link made with `scripts/link-skill.sh <name>`.

## Correct: one line
1. Find which step or checklist line allowed the mistake.
2. Change that one line; add a line only when none covers it. State the wanted behaviour.
3. Show the diff, save after a yes, then redo the task with the changed skill.

Done when: the redone result passes the checklist and the skill diff is one rule.
