# How agents work with Recollie

An agent gets a small context for the project it works on. Recollie notes that a context was given; that does not prove that the model followed it.

## Beginning

With the real session ID, call `memory_session_open(session_id, project, query, agent, token_budget=1800)`. It returns the decisions that are valid now, and separately in `working_context` the state of the project and its open tasks. Every answer begins with `general_rules`, the titles of the person's rules for every project, which take up a quarter of the budget at most. The full text of a rule comes along when the question is about it. The archive is never loaded as a whole.

Without a session ID, do not invent one: use `memory_context`. For more detail open one record with `memory_note`, or a few messages with `memory_source`.

## Lasting records

For a direct decision or preference of the person, a verified result or a changed blocker, first find the exact quote with `memory_find_evidence`, then call `memory_record`. Words from the past are no permission for today. Tasks written by agents, messages from one session to another, and Codex texts in the role of the user whose origin is unknown are never accepted as a decision of the person. Conclusions and unclear things stay `candidate`.

Hidden reasoning, raw tool output, keys, passwords and small talk are not saved. The state of a task is not a lasting decision.

## End

Close an opened session with `memory_session_close(session_id, agent)`. If the lasting records were already saved with `memory_record`, `proposals` can stay empty. Otherwise up to 12 can be sent together:

```json
{
  "title": "What was decided",
  "body": "A short, scoped record",
  "project": "Project",
  "kind": "Karar",
  "certainty": "candidate",
  "evidence": {"conversation": "REAL_SOURCE_HASH", "turn": 0, "quote": "The exact words of the source"}
}
```

`kind` is one of `Karar` (decision), `Tercih` (preference), `Kural` (rule), `Plan`, `Sonuç` (result). These words are stored the same way in every language.

Every proposal passes the same check as `memory_record`. The answer says `saved`, `rejected` or `not_saved` for each. A free `summary` is not kept. A closed session answers new proposals with 409, so that nothing is saved twice; use `memory_record` then.

## Watching

`GET /api/v2/agent-activity` shows four things: conversations found at their source, contexts that were given and with which records, records that were saved, and open or closed sessions. An agent that was running before the installation has to load its tool list again before it sees the memory tools.
