# Removing the course material

Do this once the course provider has closed the peer-review form. Everything removed stays in git history; to read it later, check out the commit before the removal.

The course material is kept in one place on purpose: this folder, one marked block in the main README, one row in the docs index, and path mentions inside dated records. The word `aidevtools` appears only where something needs attention, so a search finds every spot.

## Steps

1. Delete this folder.

```
git rm -r aidevtools
```

Expected: git lists the files under `aidevtools/` as removed.

2. In `README.md`, delete everything from the line `<!-- AIDEVTOOLS:START -->` to the line `<!-- AIDEVTOOLS:END -->`, including both lines. There is one block.

3. In `_docs/index.md`, delete the row whose first cell is `aidevtools/`.

4. Find what is left.

```
git grep -n aidevtools
```

Expected: only dated records under `_docs/decisions/`, `_docs/planning/`, `_docs/records/`, `_session-summaries/` and `_human-tasks/`, where a path in backticks now points at a removed file. Change each path to plain text, for example from `aidevtools/planning/rubric.md` to "the course rubric (in git history)". These records are history, so change nothing else in them. A hit anywhere else (the README, `AGENTS.md`, a script, a test, a workflow) is a missing step: fix it.

5. Check that the remaining links work and the tests still pass.

```
make verify
```

Expected: it ends without an error. Then commit with a message such as "Remove course material".

## What not to remove

- `_docs/agent-kit/`: the agent process kit, which is the author's own project and is part of how this repository is built.
- `.kiro/steering/evidence-and-steps.md`: reworded to apply to any reader.
- Decision records, session summaries and human tasks: they are the project's history. They mention a rubric and reviewers; leave the words.
