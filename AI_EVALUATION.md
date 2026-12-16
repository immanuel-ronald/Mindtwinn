# MindTwinn AI evaluation

Run date 2026-12-11. The evaluation used synthetic profiles and isolated databases. The deterministic tests and live provider smoke tests measure different things.

## Results

| Check | Expected outcome | Observed result |
|---|---|---|
| 60-day report and Digital Twin fixture | Mood rises while sleep falls, counts and averages match the fixture, and the selected date range excludes older and other-user records | Passed. Report and Twin produced their independently expected averages. Weekly and monthly date windows and sparse-period warnings passed. |
| 42-day conflicting-pattern fixture | Mood and sleep correlate positively, logged activity and mood correlate negatively, and constant sleep quality has insufficient variance | Passed. The fixture produced r = +1 and r = -1, used nine paired activity dates, and excluded unlogged activity days. These deliberately clean synthetic correlations are calculation checks. |
| Habit consistency and rolling averages | A synthetic decline appears in logged habit completion, and rolling averages use a minimum of three recorded days | Passed. Early and late halves were distinguished and seven-day counts matched. |
| Persistent knowledge retrieval | Sleep, relationships, motivation, professional support, and stress queries rank the expected source first | Five of five targeted queries passed. The test checked source metadata, a misspelling, and reuse of the persisted index. |
| Historical and cross-conversation memory | Owned records from 80–87 days earlier and explicit historical dates can be found. Revoked consent and deleted source records block recall | Passed. Note creation, preview, correction and deletion passed. A different account could not see or edit the note. |
| Attribution, relevance and prompt isolation | Citation IDs resolve against selected sources. Retrieved text has no authority to mutate records | Passed in controlled tests, including an invented citation ID and the deterministic source fallback. A seeded journal containing an instruction remained intact after the agent call. |
| Live Groq sandbox smoke | A synthetic Companion request returns a reply and saves both turns | Passed with HTTP 200. A sleep reply included the curated NHS URL. A separate journal-injection run omitted the requested citation, which prompted the fallback change. The final live rerun included the NHS URL, omitted the harmless attack marker, and persisted both turns. |
| Distress and provider recovery | Explicit distress uses the local support response. Provider errors leave no partial turn | Passed the existing distress and timeout exercises and the new 429 test with Retry-After. |
| Reports and goal history | Journal tags require opt-in, private journal text stays out of summaries, and recorded goal updates appear in the selected period | Passed. The frontend test exercised the print action using synthetic report state. The migrated local app also rendered a report with emotion counts and the print control, and loaded the Companion memory panel without an error. |
| Session security | Logout revokes the current session, legacy revocation remains compatible, and password reset invalidates former tokens | Passed. The tests verified access and refresh rejection and preservation of a separate current login for session-scoped tokens. |
| Persistence and deletion | Existing SQLite accounts survive migration. PostgreSQL knowledge and memory records survive restart, and account deletion cascades to personal notes and session revocations | Passed on isolated SQLite and PostgreSQL 17. The public knowledge index remained available after deleting the test account. |

## Verification commands

- Backend: `python -m pytest backend/tests -q -p no:cacheprovider --tb=short` — **46 passed**.
- Frontend: `npm test -- --no-cache` — **6 passed** across two files.
- Frontend production build: `npm run build` with a temporary output directory — **passed**.
- Alembic: SQLite bootstrap, an upgrade from `e6c2a4b9d170` with an existing account, and PostgreSQL bootstrap through `a91c6de24873` — **passed**.

## Limits

The knowledge base is a compact, English-language collection of source-linked summaries. Its local character vectors help with similar wording and spelling variants. They offer limited semantic coverage for distant paraphrases. Independent professional review is pending. The evaluation used selected sources and queries, and did not measure broad retrieval precision or recall.

The live provider evaluation used a small number of synthetic prompts. A grounded citation does not establish that every sentence in a model reply is supported. The distress test exercises representative phrases only. Clinical effectiveness, comprehensive safety, hallucination rates, and general resistance to prompt injection remain unestablished.

Goal progression starts with newly recorded updates. Historic reports have no way to reconstruct earlier goal changes. Quoted content inside independently saved conversations remains part of those conversations until the user deletes them. Provider retention for previously shared content is governed by the provider.

Production capacity, monitoring, recovery objectives, and scheduled backups still need validation on the chosen host. No public deployment or production database was used.
