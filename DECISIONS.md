# Decisions

A record of the main design choices in this project and the reasons behind them.

## Use case

A customer support bot for Kubernetes: a user asks a how-to question, the bot answers from the official documentation and links the pages it used.

## Choices

| Decision | Choice | Why |
|---|---|---|
| Corpus | Kubernetes documentation, English only (`content/en/docs` in `kubernetes/website`) | Real support-bot use case; clean markdown; technical facts are checkable, so the eval set is quick to label |
| Embeddings | Local: `bge-small-en-v1.5` vs `e5-base-v2` | Free, runs on a consumer GPU, and allows a two-model comparison |
| Generation | Anthropic API (Haiku for evaluation runs) | Low cost per eval run; API key stored in Azure Key Vault when deployed |
| Vector store | PostgreSQL + pgvector (Docker image `pgvector/pgvector:pg17`) | Free locally, widely used in industry, and keyword search can live in the same database |
| Reranker | `bge-reranker-base` (local cross-encoder) | Measurable quality gain; CPU latency in deployment is reported |

## Corpus version

| Field | Value |
|---|---|
| Source repo | https://github.com/kubernetes/website |
| Commit | `0458d998eb8dec8fccfdf60f993cf87803504d05` |
| Pinned on | 2026-12-01 |
| Folder | `content/en/docs` |
| Markdown files | 1,729 |

The corpus is pinned to one commit so the evaluation set stays valid: if the docs change, the correct answers can change too.

## License

The Kubernetes documentation is © The Kubernetes Authors and distributed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). This project credits the source in the README, in the deployed app, and by linking source pages in every answer.

## Open questions

- Whether to include the generated reference pages (API and `kubectl` reference) or limit the corpus to concepts, tasks and tutorials.