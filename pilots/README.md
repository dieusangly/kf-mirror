# Experiments and results

Use [project guides](../doc/README.md) for procedures shared across experiments.
The [artifact inventory](../artifacts/README.md) locates the private inputs and
outputs required for replay. Keep the original run directories and access controls.

## AML/CFT

| Experiment | What the evidence supports |
| --- | --- |
| [Document structuring](aml-cft/document-structuring/README.md) | Compare Docling and Unstructured on the same originals. The retained Docling structure passed review. |
| [Retrieval](aml-cft/retrieval-evaluation/README.md) | Compare retrieval on 123 unreviewed questions. Anchor matches measure coverage, not answer correctness. |
| [Symbolic reasoning](aml-cft/symbolic-reasoning/README.md) | Replay 242 accepted language versions, including [beneficial ownership](aml-cft/symbolic-reasoning/beneficial-ownership.md) and [KYC](aml-cft/symbolic-reasoning/kyc.md). |
| [Assistant evaluation](aml-cft/assistant-evaluation/README.md) | The live review scored 264/288 and failed acceptance. Offline checks cover preparation and replay. |

## French Tax Law

Open `training_plan.md` for the pilot’s approvals, objectives, results and limitations.
Use `gpu_runbook.md` with that pilot’s scripts and dependencies for RunPod
execution and local verification. Keep test references, grades and sealed
returns with the evaluator.

The documented export and preparation commands supply the original plan paths
while frozen verifiers run. For a standalone archived verifier, prefix its
command with `.venv/bin/python -IB scripts/training/replay_plan.py N` from the
repository root, replacing `N` with the pilot number. Use absolute paths if the
verifier requires a different working directory. The [helper](../scripts/training/replay_plan.py)
requires a writable `doc/` directory and refuses to overwrite an existing plan.

| Pilot | Question and results | Execution |
| --- | --- | --- |
| 1 | [Can the training and reload pipeline work on 12 examples?](tax-law/pilot-1/training_plan.md#t5-local-full-result) | [Pilot 1 runbook](tax-law/pilot-1/gpu_runbook.md) |
| 2 | [How does a 300-case adapter compare with the base model?](tax-law/pilot-2/training_plan.md#sealed-test-results) | [Pilot 2 runbook](tax-law/pilot-2/gpu_runbook.md) |
| 3 | [Do richer explanations or more cases help?](tax-law/pilot-3/training_plan.md#sealed-test-results) | [Pilot 3 runbook](tax-law/pilot-3/gpu_runbook.md) |
| 4 | [Does detailed reasoning before the conclusion improve scores?](tax-law/pilot-4/training_plan.md#t5-test-results) | [Pilot 4 runbook](tax-law/pilot-4/gpu_runbook.md) |

Pilot 4 closed on 30 December 2026. Trial D improved on B on the reused test set,
but validation was inconclusive and 31 of D's 100 test answers contained critical
errors. The recommendation is independent expert review on fresh cases.
