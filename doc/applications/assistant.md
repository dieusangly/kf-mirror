# Reasoning assistant

Ask in English or French without selecting a family, category or language. The
chat app uses accepted reasoning policies, the published document corpus or labelled
general knowledge, with conversation history for clarification and follow-ups.
Inspect proofs, sources and question interpretation beside each answer.

## Start

From the repository root, with [pipeline dependencies](../knowledge-engineering/pipeline.md#1-install-and-select-inputs)
installed. Automatic mode also requires the accepted reasoning packages:

```sh
source .envrc
.venv/bin/python -m streamlit run apps/assistant/app.py --server.port 8502
```

Open `http://localhost:8502`. `OPENAI_API_KEY` enables interpretation, explanation
and general answers. `KF_DATABASE_URL` and a published `aml-cft-pilot-13` snapshot
enable the document route; see [publication](../knowledge-engineering/pipeline.md#7-rebuild-the-postgresql-search-projection).
Without that database, document requests report unavailability. Startup makes no
model calls; submitted questions can incur embedding and LLM costs.

Choose **Automatic** for reasoning, document questions, clarification or general
knowledge. The router chooses a route for each question. Conversation history
in this mode lasts for the Streamlit session.

Choose **Document search** to bypass routing. In the sidebar, select the corpus
and published snapshot, search method, retrieval mode and sources. Open the
provenance graph before asking a question, or inspect the citations, retrieval
details and feedback controls on a saved answer. This mode keeps its own
conversations and feedback in PostgreSQL. The private `chat_token` in the URL
restores access to saved conversations in that database. To use an older
bookmark, open its path and query string on the unified assistant's port.
[Direct document search](../knowledge-engineering/pipeline.md#8-run-the-document-assistant)

Try in **Automatic** mode:

- “Selon la politique de l'exemple, un client enregistré comme PPE doit-il
  obtenir une approbation de la direction ?”
- “What is a COSI?”
- “Arden is an unlisted company registered in France. Arden is a client of
  Rivage, an obliged financial institution. The assessment date is 6 July 2026.
  Nora is a natural person. Nora directly holds more than 25% of Arden’s voting
  rights. Does Nora qualify as a beneficial owner of Arden under the voting
  rights criterion?”

## Routing and retrieval

Each submitted question follows three steps:

1. **Retrieve accepted policy contexts by vector similarity.** The registry derives
   contexts from the accepted synthetic and source-backed BO and KYC batches and
   deduplicates identical policies. It embeds scope, clauses and vocabulary meanings/signatures, excluding
   saved customer facts, queries, reference answers and results. Cosine similarity
   against the question selects up to `candidate_limit` contexts (default **6**),
   prioritising the previous policy for follow-ups. Accepted rule-free lookup
   vocabularies are appended separately, so the router can receive more than six
   candidates.
2. **Preview document evidence by keyword search.** Read-only search over question
   content terms supplies at most **5 passages**, prioritising matches over
   surrounding context. This preview uses neither vector search nor LLM reranking;
   unavailable document services are reported to the router.
3. **Route and interpret in one LLM call.** `steps.question_interpretation` uses
   [`assistant_route_v1.txt`](../../src/knowledge_foundry/prompts/assistant_route_v1.txt)
   with the question, bounded user history, policy candidates and document preview.
   It selects a route and, for reasoning, one candidate, case entities, facts with
   exact user quotations, and a separate symbolic query. Source-backed cases
   also cite their assessment scope. KYC cases distinguish the client, any
   representative, the institution and the account dossier.

| Route | When it applies | What follows |
| --- | --- | --- |
| `reasoning` | Supplied facts and a question match one accepted policy or lookup vocabulary. | Build a fresh case, execute the symbolic engine and check its proof. |
| `documents` | Actual requirements, laws, corpus inventory, definitions or acronyms such as COSI. | Run full document retrieval and cited answering, even when the preview did not contain the answer. |
| `clarify` | Policy applicability, identity or temporal scope is ambiguous; requested logic is unsupported; or facts cannot be translated faithfully. | Ask a short question identifying the missing distinction. |
| `general` | Ordinary conversation outside sources or explicitly requested general knowledge. | Generate a labelled answer without an engine-checked proof, subject to the document check below. |

The synthetic policies are fictional demonstrations. The BO and KYC policies
use pinned regulatory passages in the scopes below. For an applicable
policy, missing premises yield `unknown`.
Code also returns clarification when interpretation validation rejects a reasoning
case. Failures in routing, policy search or engine execution produce an error.

Full document answering uses `documents.retrieval_config`, currently
[`config/retrieval-multilingual.json`](../../config/retrieval-multilingual.json):
`search.method: combined` combines keyword and vector retrieval, with
`search.rerank: true`. Its `answer.model` is `gpt-6-luna` with low reasoning effort.
This is separate from the lightweight preview and accepted-policy search.

If the router proposes general knowledge and the preview contains passages, the
full document assistant checks the question first. Only explicit insufficient
evidence permits that proposed general answer; errors and unavailability remain
document outcomes. An explicit request for general knowledge bypasses this check.
A selected document route never switches to general knowledge on insufficient
evidence, unavailable services or invalid output.

## Symbolic reasoning and proof

1. **Build a fresh case in code.** The adapter copies only selected accepted rules,
   incompatibilities, vocabulary and required rule constants. Customer assertions
   come exclusively from cited user text. It validates citation locations, literal
   entity mentions, predicate arity/types and query variables. A broad question
   citation is narrowed only when it contains one explicit question sentence.
   Questions and conditionals cannot supply facts; assistant messages are excluded
   from this interpretation input. No customer identity is mapped to a pilot identity.
2. **Execute and check.** The symbolic engine binds variables and applies rules to
   this runtime encoding, including direct lookup with zero rules. Explicit
   negatives, positive exception clearance and conflicts retain their accepted
   semantics. Code checks the proof against this exact encoding and query before
   displaying a result.
3. **Explain and inspect.** A subsequent `answer_verbalization` LLM call explains
   the checked result. Inspect supplied excerpts, encoded facts/entities, query,
   proof and sources in the UI. Fact steps cite user text. BO policy steps point
   to exact excerpts in the source panel with the article, edition, locator and
   official link. Wording with a changed status or proof-step list falls back
   to the checked result and retains the selected scope and evidence.

Encoding an assertion does not verify its truth. Independent semantic review must
assess fact/query interpretation, explanation accuracy and legal applicability:
models can omit or mistranslate assertions despite valid citations and structure.

Each request builds a new case identity; the service stores no case encoding between
calls. A clear follow-up may cite prior user assertions only within the established
policy context. **New conversation** clears the history, pending question and private
query cache. Empty history always starts an independent case. Ambiguous corrections
or temporal changes require clarification rather than combining assessment scopes.

## Configuration and local providers

Set each role's `model` and `reasoning_effort` in
[`config/aml-cft-reasoning-assistant.json`](../../config/aml-cft-reasoning-assistant.json):

| Configuration path | Purpose | Model | Reasoning effort |
| --- | --- | --- | --- |
| `steps.question_interpretation` | Routing, policy selection and fact/query translation | `gpt-6-luna` | `medium` |
| `steps.answer_verbalization` | Explain the checked symbolic result | `gpt-6-luna` | `none` |
| `steps.general` | General conversation | `gpt-6-luna` | `low` |

Each role also has input/output limits, a timeout and zero retries. Input estimates
use `cl100k_base`; provider counts can differ. Set `KF_ASSISTANT_CONFIG` to override
the file and restart to reload.

`scenario_search.embedding.model` is `text-embedding-3-small` with `dimensions: 1536`.
Uncached policy contexts are embedded on demand; subsequent questions reuse the
persistent cache at `artifacts/assistant/aml-cft/embeddings`. Cache keys
include text, provider, endpoint, model, dimensions and preprocessing version;
`reasoning-policy-text-v2` separates policy inputs from the former scenario cache.
Question vectors stay in session memory. Embedding failures stop the request
without fallback. The engine consumes the fresh symbolic case, not vectors.

Service responses retain retrieval, proposed/selected routes, API usage, latency
and estimated LLM cost for diagnostics; raw technical details are not shown in chat.

For local operation:

- Set each role's `provider` to `local`, `endpoint` to its loopback `/v1/responses`
  URL and `model` to the served ID; use `reasoning_effort: null` if unsupported.
  The server must support strict JSON schema and completed Responses-style output.
- Set `scenario_search.embedding` to a local provider, loopback `/v1/embeddings`
  endpoint and the served model/dimensions. It must accept those dimensions and
  return an OpenAI-style embedding response.
- Set `local_only: true` to require local providers and disable the entire cloud
  document adapter. Local requests send no cloud key, refuse redirects and never
  fall back to cloud. Local runtimes/models and a fully local document route still
  require installation and validation. In **Document search**, local-only mode
  restricts retrieval to keywords and answers to exact excerpts.

Automatic mode keeps the conversation in session memory and does not persist raw provider responses. OpenAI LLM requests
use `store: false`, which does not establish provider retention policy. Cloud mode
sends input to the provider; avoid sensitive data. This development UI has no
production authentication/access controls.

## Register another accepted dataset

[`config/aml-cft-reasoning-datasets.json`](../../config/aml-cft-reasoning-datasets.json)
owns package paths and pinned acceptance/status hashes. Loading checks prerequisite
hashes and accepted cases/languages.
[`config/aml-cft-reasoning-vocabulary.json`](../../config/aml-cft-reasoning-vocabulary.json)
defines predicate meanings and argument roles; keep it aligned with accepted
signatures.

After an independent Stage 4 review accepts a new batch, register its manifest,
inputs, encodings, acceptance, status, engine configuration and schema. For
`source_backed`, pin the source index and resolve each rule's passage IDs.
Test applicability and source rendering against the accepted engine contract.

See the pilot guide to [find accepted cases and sources](../../pilots/aml-cft/symbolic-reasoning/README.md#find-accepted-cases-and-sources).

## Source-backed beneficial ownership

The BO package applies to **6 July 2026** assessments of unlisted
French-registered clients of financial institutions covered by Article L. 561-2.
State the company, institution, their business relationship and assessment date.
Use a named month or an ISO date.
The enabled contexts cover a supplied register entry, stipulated capital and
voting-rights threshold findings, general-meeting control, majority appointment
or removal power and the natural-person SAS president fallback. The capital
context detects opposing direct-capital findings with the same interest, date
and measurement basis. The fallback requires the same institution to have
completed the first-paragraph assessment, identified no qualifying natural
person and expressly recorded no money laundering or terrorist financing suspicion.
The fallback rule binds the named company across its premises and conclusion.

Threshold categories must be supplied. The engine does not calculate percentages
or indirect holdings. General legal questions use the document route.

## Source-backed KYC

The KYC package covers **6 July 2026** assessments of ordinary bank account
opening by French credit institutions subject to Article L. 561-2. State the
client type, client, institution, account dossier and date. Confirm the absence
of a special regime or simplified due-diligence exemption. For a representative
question, state who acts for the French company. The assistant applies the
selected policy to the named parties, documents and facts supplied for the case.

The package covers document and verification-date lookups, identification,
identity verification, representative powers and verification timing. The
fallback uses measures on the same eligible document and requires corroboration
of all identification details. A conflict over sole opening authority withholds
that conclusion and leaves the separate identity proof usable.

Contributors can find the **16 accepted bilingual cases** under **Scénarios →
Famille KYC → Règles sourcées**. The case detail shows its references and proof
steps.

## Validation and evaluation status

```sh
PYTHONPATH=src:tests .venv/bin/python -m pytest tests/assistant/test_reasoning_assistant.py tests/assistant/test_reasoning_assistant_search.py tests/assistant/test_reasoning_assistant_ui.py tests/assistant/test_reasoning_assistant_inputs.py tests/assistant/test_reasoning_assistant_kyc.py tests/applications/test_contributors_auth.py -q
.venv/bin/python scripts/reasoning/replay_reasoning_pilot.py --output /tmp/reasoning-pilot-replay-NEW.json
```

Use a fresh output filename. The pilot replay verifies results and certificates
for 192 synthetic, 18 BO and 32 KYC versions without API calls. Fresh French
and English fixtures test BO and KYC deductions, missing premises, conflicts,
scope and source rendering. Live routing and interpretation for these packages
need separate evaluation.

Runtime tests use separate development fixtures and establish orchestration and
data integrity. The final live evaluation is **not accepted —
`completed-with-failures`**: routing and construction compatibility remain blockers,
with both repair rounds exhausted. The [evaluation guide](../../pilots/aml-cft/assistant-evaluation/README.md)
owns scores, evidence, generalization limits and prerequisites for further runs.
The archived evaluation preflight requires its original registry hash.
