# Knowledge Foundry

Knowledge Foundry turns source documents into evidence that people can search,
review and use to check answers. The AML/CFT pilots explore document retrieval
and symbolic reasoning. The French Tax Law pilots use reviewed cases to train
and evaluate specialist models.

| I want to… | Start here |
| --- | --- |
| Build a corpus and trace claims to their sources | [Document pipeline](doc/knowledge-engineering/pipeline.md) · [Graph viewer](doc/knowledge-engineering/pipeline.md#6-build-the-knowledge-provenance-graph) |
| Create, verify or review cases | [Reasoning Foundry](doc/reasoning-foundry/contracts-and-workflow.md) · [Tax case explorer](apps/reasoning_foundry/README.md) |
| Ask a question or contribute domain knowledge | [Assistant](doc/applications/assistant.md) · [Corpus LCB-FT](apps/contributors/README.md) |
| Reproduce an experiment or compare model results | [AML/CFT and Tax Law pilots](pilots/README.md) |

## Check a checkout

From the repository root, use the [project environment](doc/knowledge-engineering/pipeline.md#1-install-and-select-inputs).
This offline check verifies the source manifest and the HTML and PDF examples.

```sh
.venv/bin/python -I scripts/evaluation/validate_artifact_examples.py
```

The [fictional parcel example](doc/reasoning-foundry/contracts-and-workflow.md#reproduce-the-fixture)
also runs without private pilot data. Live applications and historical replays
need the corresponding [local artifacts](artifacts/README.md).

## Repository map

- [Guides](doc/README.md) cover reusable procedures. [Pilots](pilots/README.md) group training plans, results, runbooks and tools by experiment.
- [Python packages](src/knowledge_foundry/) implement the [architecture](doc/architecture.md). [Commands](scripts/README.md) and [apps](apps/) expose them.
- [Configuration](config/), [schemas](schemas/), [source documents](data/) and [examples](examples/) define the inputs and formats.
- [Tests](tests/) cover the packages and workflows. Use the [regression guide](doc/validation/regression-baseline.md) for private data, PostgreSQL and OCR checks.
