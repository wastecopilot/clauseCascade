# ClauseCascade

**Know the impact before you commit.**

Local-first contract intelligence powered by RelateDB. ClauseCascade connects obligations across agreements so teams can explore the downstream financial and operational consequences of a decision before committing to it.

## From contracts to connected decisions

A delayed delivery can trigger a service-level charge, postpone customer acceptance, and defer payment across separate agreements. Searching one document at a time does not reveal that chain. ClauseCascade makes it explicit, traceable and interactive.

| Capability | What it delivers |
| --- | --- |
| Contract library | AI-assisted extraction from PDF and TXT, with human approval and source quotations |
| Knowledge graph | Connected milestones, obligations, payments and penalties |
| Scenario laboratory | Deterministic delay propagation, grace periods, schedule buffers and capped charges |
| Risk intelligence | Dependency bottlenecks and potential financial exposure |
| Evidence investigator | Hybrid retrieval and Gemini tool calling grounded in contractual evidence |
| External agents | Read-only MCP tools for portfolio inspection, evidence and scenario comparison |

## See it in action

Load the default fictional portfolio and simulate a **15-day production delay**. The modeled outcome is **$5,000 in potential penalties** and **$80,000 in postponed payments**. Select a graph node to inspect the source clause, then compare alternative delays.

For a larger example, choose **Enterprise portfolio**: 12 fictional agreements, 31 provisions and 23 dependencies. The sample PDF and TXT agreements also support an end-to-end document review workflow.

## Quick start

Python 3.12 is recommended. Windows is locally verified; Linux and macOS instructions are provided in the [technical guide](TECHNICAL_GUIDE.md), but equivalent acceptance testing is pending.

```powershell
git clone https://github.com/wastecopilot/clauseCascade.git
cd clauseCascade
powershell -ExecutionPolicy Bypass -File .\setup.ps1
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

Open **http://127.0.0.1:8000**. No API key is needed for native graph exploration, deterministic simulations or retrieval. For AI extraction and investigation, edit the generated `.env` using your own provider credentials and an accessible model; see [.env.example](.env.example). Never commit credentials. Provider calls may incur charges.

## Architecture

```mermaid
flowchart TD
    A[PDF / TXT agreements] --> B[AI extraction and source verification]
    B --> C[Human review and rule validation]
    C --> D[(Native RelateDB)]
    D --> E[Cypher dependency traversal]
    D --> F[Full-text and vector retrieval]
    E --> G[Deterministic financial simulation]
    F --> H[Evidence-grounded AI investigator]
    G --> H
    G --> I[Web workspace]
    H --> I
    D --> J[Read-only MCP tools]
    G --> J
```

**RelateDB is the intelligence foundation**, not an auxiliary database. Persistent Clause nodes and TRIGGERS relationships support native Cypher traversal, while native full-text and vector indexes supply evidence for the investigator. Python calculates propagated delays and monetary effects from reviewed rules; the model does not invent the financial arithmetic. See [architecture](ARCHITECTURE.md) for details.

### Inspect the graph

The repository includes [`data/enterprise_sample.rl`](data/enterprise_sample.rl), a native persistent database containing 31 fictional provisions, 23 relationships and initialized indexes. Its reproducible source is [`data/enterprise.json`](data/enterprise.json). Inspect a copy with a compatible Relate client, or load the enterprise portfolio through the application. Runtime workspaces remain local.

## Evaluation

| Check | Recorded result |
| --- | --- |
| Automated regression suite | 33/33 passed in a fresh Windows environment |
| Synthetic simulation fixtures | 102/102 passed |
| Native simulation benchmark | 25.81 ms total in one local run |
| Responsive layout checks | 40/40 across eight views and five viewport widths |
| MCP protocol | Handshake, discovery and read-only tool execution passed |

| Retrieval strategy | Mean retrieval recall | Mean citation recall |
| --- | ---: | ---: |
| Keyword | 94.44% | 94.44% |
| Hashed-token vector | 96.30% | 96.30% |
| Hybrid + graph expansion | 100% | 100% |

The retrieval comparison uses nine authored fictional questions, 27 generated answers and an equal six-clause evidence budget. Hashed-token vectors are lexical rather than pretrained semantic embeddings. These figures describe a limited fixture evaluation, not independent legal or general answer accuracy. Timing is hardware-dependent. See [evaluation](EVALUATION.md), [recorded results](rag_results.json) and [verification](verification.txt).

## Reproduce the results

```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe benchmark.py
```

The core suite requires no paid model calls. Browser, retrieval and MCP commands are in the [technical guide](TECHNICAL_GUIDE.md).

## Security, scope and responsible use

ClauseCascade is a local single-user decision-support prototype, not legal advice. All bundled agreements are fictional. Review extracted dates, evidence and financial rules before approving a portfolio. Text-based PDFs are supported; scanned-document OCR, production authentication and multi-tenant isolation are outside scope. AI features may send document text to the configured provider with user consent. Keep the service on loopback and never publish private workspace data. See [security](SECURITY.md).

## AI-assisted development

Generative AI was used extensively for architecture exploration, code, UI, debugging, tests, fictional agreements and documentation. The entrant performed local integration, installation, workflow validation and release testing. At runtime the model assists extraction and investigation; graph traversal and financial arithmetic are deterministic.

Built for the Relate by Neo4j hackathon. Licensed under [MIT](LICENSE); dependencies retain their own licenses.
