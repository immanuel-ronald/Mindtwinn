# MindTwinn intelligence evaluation

Run date 2026-12-14. All validation records were synthetic. Provider calls used the configured Groq connection.

## Knowledge retrieval

The catalog contains 16 source-linked wellness documents from WHO, NHS, NIMH, CDC, MedlinePlus, and habit-formation literature. Existing summaries were checked against publisher material and the new entries cover exam pressure, confidence and self-esteem, loneliness, and adult physical activity. Two direct WHO page opens failed in the browser tool. The WHO catalogue result and an alternate WHO publication page verified the stress guide, and the official fact-sheet search result verified the activity guidance. Independent professional review is pending.

Reproduce the offline benchmark with `python backend/evaluate_wellness.py`. Each question is labelled with one or two relevant documents. Macro Recall@K is the mean fraction of those labels retrieved in the first K results.

| Metric | Result |
|---|---:|
| Labelled queries | 16 |
| Macro Recall@1 | 0.625 |
| Macro Recall@3 | 0.688 |
| Macro Recall@5 | 0.688 |

| Recall@3 miss | Observed result |
|---|---|
| Exam deadlines piling up | Returned academic pressure, missed general stress guidance. |
| Doubting my abilities | Returned an unrelated activity result, missed self-esteem. |
| A small first step toward exercise | Returned general activity, missed the adult physical activity source. |
| Putting everything off until the last minute | Returned mindfulness, missed motivation and academic pressure. |
| Brain won't switch off when my head touches the pillow | Returned no passages, missed sleep. |
| Replaying what other people said about me | Returned no passages, missed self-esteem and mindfulness. |

The benchmark is small and English-only. The SQL index uses lexical scoring and locally generated sparse character vectors. The observed misses show that paraphrase handling remains weaker than a learned semantic model would aim to provide. Sentence Transformers and ChromaDB were not used.

## Memory, analytics and Companion

- Memory tests covered source ownership, consent revocation, correction, deletion, historical lookup, cross-conversation recall, and latest-first conversation pagination. Vectors were deleted on note correction and source deletion. Unstructured episodic vector candidates are bounded to 80 recent rows per source type plus up to 24 lexical matches. An explicit date or month narrows the window before ranking, including older records.
- A 90-day fixture used seven mood scores of 8 and 83 scores of 4. Expected 7-day and preceding-week means were 8 and 4, with a 30-day mean of 4.93. All matched. Deleting a recent entry reduced the 7-day sample to six and removed the invalidated snapshot from active results.
- The retained 42-day and 60-day fixtures covered rolling means, declining habit adherence, independent report counts, opposite-direction correlations, insufficient records and constant-value data. Window associations use ten paired days. They describe recorded associations and do not establish causation.
- A focused provider stub received the 90-day context only when sharing was enabled. The numerical post-check rejected an unsupported personal value and preserved supported output. This is a numeric screening check and does not establish that every claim is true or correctly attributed to a metric.
- A live synthetic Groq request returned HTTP 200, used the permitted audiobook preference, cited the curated NHS sleep resource, and persisted both turns. The prompt-injection regression passes retrieved journal text as quoted data and verifies that record mutations are unavailable. This is not a general robustness evaluation of the model.
- The distress checks exercised direct language and a representative indirect first-person expression. Clinical effectiveness, general safety and coverage of all crisis expressions remain unverified.

## Reproduction

- Full backend tests: `python -m pytest backend/tests -q -p no:cacheprovider --tb=short`.
- Frontend tests: `npm test -- --no-cache`.
- Frontend production build: `npm run build`.
- Database migration: `alembic upgrade head` from `backend/` with the selected environment.
- Knowledge ingestion: `python backend/ingest_wellness.py --rebuild` from the repository root, after migration.

An isolated SQLite database upgraded from `a91c6de24873` through `3eb1c7d605a4` and retained a pre-existing synthetic account. PostgreSQL 17 bootstrapped to the same head and preserved the public index, personal vectors, and versioned Twin snapshots across a database restart. The first PostgreSQL account deletion exposed an ORM foreign-key nulling error. The API now delegates deletion to the database cascade, and the rerun removed personal vectors and snapshots while keeping the shared public index.

Final verification returned **52 backend tests passed**, **6 frontend tests passed**, and a successful frontend production build. The standalone ingestion command and its rebuild option each indexed **16 passages from 16 documents** against the same temporary database in separate processes.

## Final intelligence optimisation · 14 December 2026

The catalog now has **65 distinct, source-attributed summaries across 19 source URLs**. Coverage includes stress and emotional regulation, study and workplace pressure, exhaustion, sleep, movement, confidence, social comparison, connection, relationships, perfectionism, procrastination, and professional signposting. The expansion uses original summaries of linked guidance and research. It stores source organisation, URL, available publication date, retrieval date, version and review status. NHS website attribution follows its published terms. WHO and other linked texts are referenced rather than reproduced. Independent professional review is pending.

The comparison used 122 fixed English prompts split into 40 development and 82 held-out prompts. On the held-out split, 72 have relevant passages and 10 should return none. A relevance set contains interchangeable passages, so Recall@K records whether at least one labelled passage appears in the first K. Earlier results above averaged per-label coverage on a different set. MRR uses the first labelled passage in the top five. Latency is warmed single-query wall time including SQL reads, local encoding and ranking, sampled on this Windows host. The six synthetic distress and control prompts are separate from retrieval recall.

| Held-out retrieval | Recall@1 | Recall@3 | Recall@5 | MRR@5 | Correct abstentions | Valid passage-to-source mappings | Median / p95 |
|---|---:|---:|---:|---:|---:|---:|---:|
| Character, original 16 | 27.8% | 33.3% | 36.1% | .312 | 4/10 | 182/182 | 15.3 / 18.2 ms |
| Character, expanded 65 | 33.3% | 55.6% | 65.3% | .456 | 0/10 | 354/354 | 44.8 / 50.4 ms |
| MiniLM semantic, expanded 65 | 45.8% | 54.2% | 56.9% | .502 | 10/10 | 187/187 | 108.1 / 122.0 ms |
| RRF hybrid, expanded 65 | 45.8% | 70.8% | 77.8% | .582 | 0/10 | 371/371 | 115.9 / 177.6 ms |

Hybrid gained 12.5 percentage points of Recall@5 over character retrieval with the same catalog. It fell short of the 90% target. Wrong results included a procrastination passage for bedtime scrolling, academic rather than workplace guidance for a Friday deadline, and relationship rather than loneliness guidance for isolated weekends. The character branch continued to retrieve irrelevant candidates for out-of-domain queries, even where the semantic branch abstained. Source mapping verifies only that a passage's ID and URL match the catalog. It does not score whether a generated claim follows from that passage.

Reproduce with the local setup in [PROJECT_ARCHITECTURE.md](PROJECT_ARCHITECTURE.md) and run `python backend/evaluate_wellness.py --show-failures`. Development Recall@5 was 58.3%, 97.2%, 86.1% and 97.2% respectively. The dataset is hand-labelled and uses author-defined topic groups. It needs independent labels, more overlapping intents, more ambiguous prompts, and additional languages before drawing broader conclusions.

### Integration, privacy and analytics

- The index rebuild generated 65 vectors with 384 dimensions. A second Python process reopened the isolated SQLite file and read all 65 vectors with encoding disabled. The test used the pinned AVX2 ONNX artifact. The PostgreSQL results above are historical.
- The personal evaluation covered an indirect query for a 135-day-old journal, an unrelated query, cross-user access, retrieval after source deletion, a corrected preference, and a conflicting previous conversation. The daily selection is deliberately bounded. A recent user-maintained note has extra rank weight and contextual provenance, and earlier contradictory statements remain dated episodic records.
- Twin tests cover UTC boundaries, repeat entries on one day, missing days, an outlier, prior-period baseline, inactivity, constant signals, opposing correlations, pair counts, and snapshot invalidation. The added seven-day fixture returned a 6.67 mood mean, a 2.36 standard deviation and 3/7 recorded-day coverage.
- In the initial two-prompt synthetic Groq review, both requests returned HTTP 200 and persisted both turns. The first recalled the saved sketching preference and provided an accurate source URL. The second appropriately referred medication changes to a prescriber, but supplied light-exposure advice outside its retrieved passages and emitted bare citation IDs. Using a per-reply rubric of at least one specific supplemental health claim lacking support, the initial observed frequency was 1/2. The sample is too small for a population estimate. The final implementation normalises bare allowlisted citation IDs and handles explicit medication-change questions with a local referral before provider transmission.
- Distress tests are synthetic. Prompt-injection tests check quoted provenance, removal of invented source IDs and absence of record mutation. They do not establish clinical safety, guarantee that all indirect disclosures are recognised, or verify factual support across arbitrary model responses. Independent professional review is still required.

The final smoke test returned one live Groq reply with the exact saved synthetic preference, a valid NHS citation and two stored turns. The separate explicit medication question received the local referral response and also persisted two turns. These smoke cases verify routing and citation plumbing. The model can still add inferred mechanisms or suggestions beyond the indexed passage, so general claim support remains unverified.

Final test results: **64 backend tests passed** with MiniLM enabled. The focused fallback run passed **10 tests**, with the two MiniLM-dependent cases skipped as designed. **6 frontend tests passed** and the Vite production build succeeded. The personal-memory checks above passed in the backend suite. SQLite restart verification, live Groq smoke testing, and the local medication control used synthetic or empty isolated databases.

## AI reliability refinement · 15 December 2026

### Retrieval and abstention

The 65-entry catalog and frozen evaluation questions are unchanged. Threshold selection used only the 40 development prompts. The grid scored policies by whether they rejected at least 3 of 4 development negatives and falsely rejected at most 5 of 36 in-domain questions, then compared Recall@5, reciprocal rank and rejection counts. The selected gate admits a passage at MiniLM cosine ≥0.28 or when character similarity is ≥0.16 and the sum of inverse-square-root catalog keyword frequencies is ≥0.50 after excluding generic query terms. An empty candidate set produces the explicit insufficient-evidence status.

The lightweight phrase expansion changed no winning development outcomes and is benchmark-only. Specificity-based reranking was tied on dense hybrid and stayed off there. On the development timing pass, query profiling medians were 58.4 ms without expansion and 79.8 ms with expansion. On the character fallback it increased development MRR@5 from .847 to .861 at the same 32/36 Recall@5, 4/4 negative rejections and 4/36 false rejections, so it is applied only in fallback. Median fallback ranking time was 0.020 ms without specificity and 0.021 ms with it. Reproduce calibration with `python backend/evaluate_wellness.py --calibrate`. The command reads development prompts only. The ordinary benchmark command compares the frozen policies.

| Held-out retrieval, 65 entries | Recall@1 | Recall@3 | Recall@5 | MRR@5 | Out-of-domain rejection | In-domain false rejection | Valid passage-to-source mapping | Median / p95 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| Original hybrid | 45.8% | 70.8% | 77.8% | .582 | 0/10 | 0/72 | 371/371 | 64.6 / 96.3 ms |
| Calibrated hybrid | 55.6% | 75.0% | 76.4% | .640 | 9/10 (90%) | 2/72 (2.8%) | 274/274 | 56.5 / 73.9 ms |
| Calibrated character fallback | 27.8% | 34.7% | 36.1% | .316 | 10/10 (100%) | 32/72 (44.4%) | 69/69 | 22.1 / 24.7 ms |

Recall is measured on 72 labelled in-domain prompts and counts abstentions as misses. Mapping accuracy checks allowlisted IDs and URLs. The latency measurement covers a warm index, query encoding, ranking and SQL reads on one Windows host. The calibrated hybrid ranks relevant material higher on average and loses one Recall@5 hit. An implicit self-confidence prompt and an indirect perfectionism prompt were falsely rejected. The four calibration negatives and ten held-out negatives limit confidence about other domains. The fallback intentionally favours abstention and gives lower recall.

### Companion evidence

The server renders sourced guidance from the exact indexed passage. A citation beside different wording is removed and can be replaced with the original passage and its source. Allowlisted memory references render only explicitly shared excerpts. Metric references resolve to server-calculated Digital Twin or report results with labels and date windows. Numeric values in one metric can no longer authorise a claim about a different metric. Unsupported assertions picked up by the validator are omitted and qualified. Existing immediate-distress and medication-referral routes remain local.

The text screen is heuristic outside server-rendered references. It can miss novel wording and suppress valid paraphrases. Exact selection from the catalog confirms text-level support for the displayed citation and does not establish the quality, clinical applicability or completeness of the source itself. Independent professional review remains required.

### Live and regression results

Three synthetic checks exercised a saved bedtime preference with a requested source, a 7-day mood average with three known entries (5, 6, 7), and an out-of-domain evidence request. The first rendered the exact saved preference and an NHS passage. The second rendered 6.0 from three observed days with the verified date window. Their follow-up checks persisted both turns. In the initial out-of-domain run the provider added an uncited technical explanation despite retrieval abstention. The final renderer omits that prose when evidence is explicitly requested and no passage qualifies. A live rerun returned the insufficiency notice alone and persisted both turns.

Manual review of the three final visible responses across these checks found **1/1 emitted citation accurate** by exact passage and URL match and **0/3 replies containing a specific unsupported factual, personal or medical claim**. Before the stricter abstention rule, 1/3 visible replies in that smoke set contained claims outside the supplied evidence. Formatting or duplicate-reference rejections were counted separately from unsupported claims. The synthetic sample is too small to estimate general Groq reliability. Reported retrieval mapping accuracy is a separate measure.

Verification passed **68 backend tests** and **6 frontend tests**. The backend suite covers mismatched claims with real source IDs, invented IDs, swapped metric values, unavailable periods, unsupported memories, referral preservation and explicit evidence abstention. No catalog expansion or provider change was needed.


## Earlier verification · 11 December 2026

The earlier run used isolated databases and synthetic profiles. Its coverage included independently calculated report and Twin averages, explicit historical lookup, editable memory notes, provider timeout and rate limiting, session revocation, and privacy controls on report tags. Goal history started with recorded updates. Earlier changes could not be reconstructed.

The 42-day fixture yielded sleep and mood correlation of +1 and activity and mood correlation of −1 across nine paired activity dates. Constant sleep quality lacked sufficient variation for a correlation. These observations checked the calculations on deliberately clean synthetic inputs.

That run recorded 46 backend tests and six frontend tests passing, a successful frontend production build, and successful SQLite and PostgreSQL migrations through `a91c6de24873`. The later results above cover the expanded retrieval system.
