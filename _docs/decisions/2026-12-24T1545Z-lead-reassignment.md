# Decision: Reassign a case under a row lock, to an Analyst only, and let the later of two requests win

One file per choice that may be revisited. **Status: approved** (the maintainer approved the groomed text of issue #394, which holds this record, with the `approved` label; copied from its `## Decision record` section).

- **Decision:**
  1. The route locks the case's row with an UPDATE that changes nothing, then reads the owner, checks, and writes. The write also compares the owner and the status.
  2. When two Leads reassign the same case at once, both are carried out in turn. The later one moves the case on from the first one's target, and both are in the audit trail.
  3. The target is an Analyst. The page offers only what the server accepts.
  4. The audit detail names both owners by display name and username, as text.
  5. `VITE_FEATURE_REASSIGN` stays, as a way to hide the control. It no longer depends on the mock.
- **Reason:** The audit entry must name the true previous owner, so the owner must not change between the read and the write. The lock ensures that on SQLite and Postgres, and `add_note` already uses it. It needs no retry, and no refusal that the contract does not have.
- **Alternatives:**
  - One conditional UPDATE with no lock: when it changes no row, the route must read again and retry, or answer with a new code.
  - `SELECT ... FOR UPDATE`: SQLite does not have it.
  - The client sends the owner it saw, and the server refuses if that has changed: a Lead never overrides a change they did not see, but the contract gets a new field and a new code.
  - Separate audit columns for the two owners: needs a migration of an append-only table, and nothing reads them.
  - A new endpoint that lists only Analysts: `GET /api/users` already gives the role.
  - Remove the flag: also changes the image's build arguments, their tests and two reference pages, for no difference on the screen.
- **Trade-offs:** The later of two Leads can move a case without having seen the first change; the audit trail shows both. The owners in the detail are text, not links to user records. A request that waits longer than SQLite's 5 seconds answers 500, as the claim does.
- **Evidence:** issue [#394](https://github.com/andrew-chung-au/socboard/issues/394) and its `PM:` comment; `_docs/decisions/2026-11-12T0834Z-data-model.md` (one owner column, and assignment history in the audit entries); `_docs/decisions/2026-11-11T1511Z-openapi-contract.md` (an Analyst as the only target).
