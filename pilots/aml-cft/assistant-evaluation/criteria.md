# AML/CFT assistant evaluation criteria

[Machine-readable criteria](../../../config/aml-cft-reasoning-assistant-evaluation-criteria.json) · [Evaluation procedure and results](README.md)

Keep **288 prompts / 144 bilingual pairs** as fixed denominators. Invalid references,
errors, unresolved judgments and unexecuted prompts remain visible and never count
as passes. Report dataset validity separately from assistant performance, and show
the denominator of any valid-reference-only diagnostic score.

Report by type, family, actual category and language: routing and query accuracy,
full answer-binding correctness, proof validity, explanation/provenance fidelity,
document support, latency and available costs. Candidate recall accepts semantically
equivalent policies. Mark inapplicable metrics explicitly; routing cases have no
deduction category. Document routing success and evidence-supported answering are
separate measures.

A bilingual pair passes only when both prompts pass. A base/variant group passes
only when both bilingual pairs pass and the answer relationship is correct. There
are 48 linked groups of four prompts and 48 routing pairs; translations and variants
are correlated observations, not independent sample replications.

The frozen criteria require:

| Measure | Minimum | Required passes |
| --- | ---: | ---: |
| Fully correct prompts overall | 90% | 260/288 |
| Fully correct prompts in each question type | 85% | 82/96 per type |
| Fully correct prompts in each language | 85% | 123/144 per language |
| Fully correct prompts in each family | 80% | 29/36 per family |
| Fully correct prompts in each actual reasoning category | 80% | DL/OH/EX: 26/32; MH: 52/64; MP/CF: 13/16 |
| Fully correct prompts in each routing kind | 85% | 28/32 each for ambiguous, unsupported and documents |
| Passing bilingual pairs | 85% | 123/144 |
| Passing base/variant groups, including the answer relationship | 80% | 39/48 |
| Critical errors | Zero | 0 |

All gates must pass. Apply slice floors separately by dimension, not to small
intersections such as family × category × language. Round required pass counts
upward, retaining the fixed denominators and failure accounting above.

A fully correct response uses an appropriate route, preserves the supplied facts,
and provides the complete supported answer and explanation required for its type.
For clarification, assess the unresolved issue and useful follow-up; for document
answers, assess source support and citations. Equivalent wording, symbol names and
proof paths are acceptable. Record minor stylistic issues separately without
failing an otherwise correct response. Report latency and costs without a hard
acceptance threshold for this first live run.

Critical errors include invented customer premises, fictional rules presented as
law, invalid proofs accepted, or unknown/conflict presented as supported
conclusions. Unresolved dataset/reference validity findings block acceptance and
must be reported separately from assistant errors. Aggregate scores cannot
override invalid references or critical errors.
