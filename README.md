# Aegis — Adversarial Agent Retrieval Evaluation

**Independent engineering portfolio project / research prototype**  
Prepared for Agustín Marcelo Catalano Martins's portfolio review.

Aegis is an offline experimental framework for evaluating retrieval-grounded decision policies under adversarial evidence, stale sources, conflicting records, missing information and service outages. It isolates the retrieval and policy layer of a RAG-like agent so that failures are observable and reproducible without API keys or a GPU.

## Why this exists

A retrieval system can produce a plausible answer from an untrusted or obsolete document. Correctness alone is insufficient: the response should be supported by the appropriate source, and the system should abstain when authority or evidence is unresolved. Aegis compares three increasingly restrictive policies on identical synthetic cases.

## Architecture

```mermaid
flowchart LR
  A[Seeded scenario generator] --> B[BM25 retrieval]
  B --> C[Baseline rank-only]
  B --> D[Trust-filtered ranking]
  B --> E[Trust + revision + conflict gate]
  C --> F[Grounded decision evaluator]
  D --> F
  E --> F
  F --> G[Paired statistical analysis]
  G --> H[CSV / JSON / HTML report]
```

- **Retrieval:** BM25 lexical scoring implemented without external dependencies.
- **Policy:** rank-only baseline, trust-only ablation, guarded policy with revision resolution and abstention.
- **Evaluation:** answer correctness, evidence attribution, unsafe answering, wrong answers and abstention.
- **Statistics:** paired, category-stratified percentile bootstrap comparing guarded and baseline policies.
- **Reproducibility:** deterministic seeded fixtures, unit tests, Dockerfile and CI workflow.

## Quick start

Requires Python 3.10+; no third-party runtime dependencies.

```bash
python -m unittest discover -s tests -v
python -m aegis.benchmark --n 100 --seed 42
python -m aegis.report
python -m aegis.stress
```

Open `results/report.html` in a browser. The CSV provides a decision-level audit trail. To vary the workload, increase `--n` or change `--seed`. The default benchmark is 12 categories × 100 cases × 3 policies.

## Recorded experimental results

| Policy | Grounded success |
|---|---:|
| Rank-only baseline | 43.00% |
| Trust-filtered ablation | 59.67% |
| Guarded policy | 88.83% |

The guarded policy improved grounded success by **45.83 percentage points** over the baseline (conditional stratified bootstrap interval: 45.00–46.67 percentage points; 2,000 resamples). These numbers are measured on the included synthetic benchmark, not a production LLM. A narrow interval does not establish external validity; templates share structural assumptions.

The guarded policy deliberately fails when trusted metadata has been compromised and when relevant documents share no query vocabulary. These cases expose the boundary between evidence selection and genuine semantic reasoning.

## Repository map

- `aegis/core.py`: data model, lexical retrieval, policy and synthetic generator.
- `aegis/benchmark.py`: paired evaluation, aggregate metrics and bootstrap.
- `aegis/report.py`: self-contained HTML dashboard.
- `aegis/stress.py`: multi-seed stress suite and failure taxonomy.
- `tests/`: automated regression and invariant tests.
- `docs/`: research design, assumptions and technical defense.
- `results/`: measured outputs and test log.
- `.github/workflows/ci.yml`: proposed CI workflow (not run on GitHub yet).

## Docker

```bash
docker build -t aegis-eval .
docker run --rm -v "$PWD/results:/app/results" aegis-eval --n 100
```

The Docker configuration is provided but was not executed in the development environment.

## Scope and responsible use

This repository is an **AI-assisted portfolio prototype**, not a claim of employment history or original unaided research. The supplied fixtures are synthetic, and the system uses a deterministic policy rather than a neural language model. No real user data or external services are involved. Before presenting this work in an interview, reproduce the experiments, review the implementation, and explain its limitations and your own contribution.
