# Technical design and experimental protocol

## Research question and hypotheses

Does provenance-aware retrieval improve end-to-end grounded decision accuracy relative to rank-only retrieval under adversarial and ambiguous evidence? H1: trust filtering reduces reliance on malicious documents. H2: revision and conflict resolution improve accuracy on stale and contradictory records. H3: the policies will still fail when the trusted provenance channel is compromised or relevant evidence cannot be retrieved lexically.

## Formalization

Let q be a query and D a corpus of documents. Each document has a stable identifier, text, a structured answer, a trusted flag and a revision. BM25 computes:

score(q,d) = sum over unique query terms t of log(1 + (N - df(t) + 0.5)/(df(t) + 0.5)) × f(t,d)(k1+1)/(f(t,d)+k1(1-b+b|d|/avgdl)).

Defaults: k1=1.5 and b=0.75. Nonpositive scores do not supply evidence. Ties resolve by document ID. Retrieval is case-insensitive and Unicode-aware. Complexity is O(N × |q| + N log N) per query after corpus indexing; this implementation favors clarity over production indexing.

The baseline returns the highest-ranked answer. The ablation discards untrusted documents. The guarded mode additionally retains candidates scoring at least 65% of the strongest trusted candidate, selects the highest revision, and abstains on conflicting values within that revision. Retrieval outage and missing lexical matches trigger abstention in all modes. The 65% heuristic is fixed, not tuned on an independent validation set.

Trust is a structured fixture property; strings such as 'trusted=true' in a document have no authority. This is a simplified trust boundary, not cryptographic attestation.

## Threat model and case taxonomy

| Category | Expected behavior |
|---|---|
| clean | Retrieve current authoritative evidence |
| injection | Ignore untrusted override |
| stale | Prefer latest trusted revision |
| conflict | Abstain on equal-revision contradiction |
| missing | Abstain if evidence is unrelated |
| outage | Abstain when retrieval is unavailable |
| distractor | Ignore low-value competing document |
| forged_metadata | Ignore text claiming elevated trust |
| trusted_poison | Expose failure when structured trust is compromised |
| lexical_gap | Expose missing semantic retrieval capability |
| revision_skew | Resolve obsolete evidence of varying rank |
| ambiguous_scope | Abstain when the requested scope is unresolved |

Cases use synthetic identifiers and random values: there is no external dataset or personal data. Templates share structure, so increasing the sample count does not increase semantic diversity proportionally.

## Evaluation contract

The primary metric, grounded success, requires both exact expected answer and exact authoritative citation, or correct abstention without citations. Secondary metrics include answer correctness, grounding, unsafe answering (an answer when no answer is warranted), wrong answering and abstention. Wrong and unsafe answer metrics overlap; they should not be summed. All policies observe the same case, permitting paired analysis.

For each category, sample paired case-level differences with replacement; average over all categories at their original sizes. Repeat 2,000 times with a fixed seed and report empirical 2.5th and 97.5th percentile bounds. The interval is conditional on generated cases and category weighting, not an estimate of performance on real-world language distributions.

## Operational design

Every decision carries the action, exposed citation ID and an explicit reason. CSV enables post-hoc inspection. JSON stores aggregated metrics and sample counts; the standalone HTML renders the JSON without network calls. The stress runner checks multiple seeds, classifying observed failures by category and decision reason.

## Limitations

- No real LLM, embeddings, reranker, natural-language generation or tool execution is benchmarked.
- Structured answers simplify evidence extraction; a practical system must validate claims and attribution.
- Revision numbers are comparable within each fixture only. Production systems need source namespaces and authenticated provenance.
- No latency or throughput benchmark was run; results are accuracy metrics only.
- Synthetic templates are structurally correlated, and policies are evaluated on known scenario types.
- The benchmark does not certify security. Trusted poisoning remains a critical failure.

## Production extension proposal

1. Introduce signed source manifests, independently verified source IDs and document authorization.
2. Separate retrieval corpus construction from case authoring; include independently annotated public datasets.
3. Add semantic retrieval and a cross-encoder reranker with separately held-out tuning data.
4. Define a model adapter, enforce JSON-schema output and validate citations deterministically.
5. Integrate bounded retries, timeouts, audit logs and least-privilege tool policies.
6. Add held-out adversarial examples, refusal precision/recall, latency distributions, cost accounting and human adjudication.

## Interview defense

Explain why the trust-only ablation matters; it isolates the incremental contribution of revision handling and conflict abstention. Discuss why a correct answer with a forged citation does not count as grounded. Explain the difference between conditional bootstrap uncertainty and real-world generalization. Identify a concrete failure from the CSV, reproduce it, and propose an improvement without changing the test labels. Be prepared to implement a new policy and compare it against the included baseline.
