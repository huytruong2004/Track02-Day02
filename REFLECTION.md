# Reflection — Privacy & Limitations

## Most-helpful memory

Long-term profile. Recipe and code suggestions become safe and personalized
without re-asking. Concrete example from `BENCHMARK.md` scenario 2: the
with-memory arm proposes Python after a simulated process restart; the
no-memory arm has no signal to work with.

## Riskiest memory if retrieved wrong

Long-term profile and `profile_update` audit episodes. Misreading "không
thích" as "thích" causes confidently wrong dietary or coding recommendations.
Mitigations in this implementation:

- Single-key overwrite on profile (no merge ambiguity; recency wins).
- Audit-trail entry on every conflict, surfaced into the prompt as
  `(audit) allergy: sữa bò → đậu nành` so the model sees the change.
- Extraction prompt restricts updates to keys the user "clearly stated or
  corrected THIS turn" — keeps stale signals out of the write path.

## Deletion path

`Agent.forget(user_id)` calls `delete_user` on each backend:

- `LongTermProfile.delete_user` — `DEL` on profile/facts/sessions Redis keys.
- `EpisodicMemory.delete_user` — unlinks `data/episodes_{uid}.jsonl` and
  drops the Chroma collection `episodes_{uid}`.
- `SemanticMemory.delete_user` — no-op (KB is shared, not user data).

CLI command: `/forget`.

## TTL justification (mirrors slides)

- Preferences: 90 days (slow churn).
- Free-form facts: 30 days (medium churn).
- Sessions: 7 days (high churn).

## PII surface

Sensitive fields: `name`, `allergy`, `diet`. Redis is local-only in this
demo. Production additions needed: encryption-at-rest, access logging, and
explicit opt-in before any extraction runs (we do **not** prompt for
consent on turn 1 — that is a gap, not a feature).

## Limitations

1. **Single-call extraction** — one LLM pass per turn; silent omissions
   happen on long messages.
2. **Uncalibrated similarity** — Chroma cosine scores aren't probabilities;
   `score = 0.7` doesn't mean "70% confident".
3. **No federated forgetting** — single-process, single-user. A real system
   needs deletion fan-out across replicas.
4. **No consent prompt** — extraction runs from turn 1. Production should
   gate it on an explicit opt-in.
5. **Shared semantic KB** — agent-discovered chunks could leak per-user
   info if not gated. We require `confidence ≥ 0.7` and assume non-PII; not
   sufficient for production.
6. **Conflict heuristic is naive** — "recency wins" with no human review
   for high-stakes fields like allergies. Real medical/dietary apps need a
   confirmation step before overwriting.
7. **LLM-as-judge bias** — the benchmark uses the same model as the agent
   to score replies; this is cheap and self-consistent but may be
   optimistic. A stronger independent model would give more credible
   scores.
