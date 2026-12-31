# Project guides

[Repository overview](../README.md) · [Architecture and imports](architecture.md) · [Offline regression checks](validation/regression-baseline.md) · [Local storage](../artifacts/README.md)

## Choose a task

| Task | Guide |
| --- | --- |
| Ingest, structure and review the 13 AML/CFT originals | [Pipeline commands](knowledge-engineering/pipeline.md) · [Provider configuration and adapters](knowledge-engineering/providers.md) |
| Use claims, topics and summaries | [Downstream uses and limitations](knowledge-engineering/downstream-uses.md) · [Provenance graph](knowledge-engineering/pipeline.md#6-build-the-knowledge-provenance-graph) |
| Model evidence, accept contributions and publish revisions | [Reasoning Foundry contracts and walkthrough](reasoning-foundry/contracts-and-workflow.md) |
| Review cases and submit feedback | [Tax Law case explorer](../apps/reasoning_foundry/README.md) · [Corpus LCB-FT](../apps/contributors/README.md) |
| Run the Assistant | [Routing and symbolic reasoning](applications/assistant.md) · [Direct document search](knowledge-engineering/pipeline.md#8-run-the-document-assistant) |
| Reproduce results or run a training procedure | [AML/CFT experiments](../pilots/README.md#amlcft) · [Tax Law plans and GPU runbooks](../pilots/README.md#french-tax-law) |

Each [Tax Law pilot](../pilots/README.md#french-tax-law) keeps approvals,
decisions and results in `training_plan.md` and execution steps in `gpu_runbook.md`.

The pinned structuring prompt starts with [document review](aml-cft-pipeline.md)
and [provider evidence](providers.md). The frozen Assistant evaluation configuration
uses the [original scoring guide path](aml-cft-reasoning-assistant-evaluation.md).

## Research and history

- [Document processing survey](research/state-of-the-art.md) and [Chrysalide open-data inventory checks](research/verification-inventaire-open-data.md)
- [Architecture review evidence](validation/regression-baseline.md#architecture-audit-records) and [retired KYC and beneficial ownership development plan](https://github.com/baracodadailyhealthtech/knowledge-foundry/blob/0810d67347640ffada1d3100db7da4c3edfe4b9f/doc/reasoning-foundry-development-plan.md)

## How the document pipeline works

```text
Sources → Ingestion → Document Structuring → Accepted Structural Chunks
        → Semantic Clustering → Claims / Topics / Summaries
```

- **Ingestion** verifies format, size and SHA-256, saving content-addressed
  originals and immutable metadata snapshots. Fetching requires `--fetch` and
  declared hashes. Without `--output-dir`, `ingest.py` only checks sources.
- **Document Structuring** runs a provider's rendering/OCR/parsing, normalizes
  located elements and native metadata, then assembles structural chunks.
  Tables, lists and other indivisible units may exceed `chunking.max_tokens`;
  model limits fail explicitly rather than truncating evidence. Provider-built
  chunks retain their boundaries.
- **Acceptance** binds passed parsing and chunking source/layout reviews to the
  exact frozen output. Automatic audits alone cannot authorize downstream use.
  Test-only acceptance requires fixture generation and embedding providers.
- **Downstream processing** consumes accepted chunks: semantic clustering keeps
  every-member similarity checks; claims/topics and recursive summaries form
  independent branches with source evidence.

Review uses `deterministic_document_structuring_review.py`: **prepare → agent
source inspection → finalize**. Extraction/chunk audits are internal checks.

`Document` records provenance. Source/document, element, chunk, evidence, claim
and topic ID contracts remain unchanged.

Store executions in `artifacts/YYYYMMDD-provider-corpus-NN/`; share originals and
pinned snapshots in `artifacts/ingested/`. Parsing repairs reuse ingestion;
rechunking reuses parsing. Provider changes invalidate parsing onward; changed
source bytes/editions require ingestion. Keep caches outside dated runs.
