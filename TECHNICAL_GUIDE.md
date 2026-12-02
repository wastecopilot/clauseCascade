# Technical guide

Local-first connected contract intelligence: review agreements, build a persistent Relate graph, and simulate the downstream financial effects of a delay. Fictional example agreements; decision support, not legal advice. Native Relate is required for submission; explicitly labeled preview mode is for development only.

## Install once, start daily (Windows)

Use Python 3.12. Clone the repository and open PowerShell in its root directory:

```powershell
powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

Edit `.env` (created from `.env.example` without overwriting an existing file). Enter your own Gemini key, or leave it blank for graph-only functionality. `AI_PROVIDER=gemini` selects the native Gemini API. Environment variables, if supplied, override `.env`. Keep all secrets local. Choose a model your project can access.

```powershell
.\.venv\Scripts\python.exe check_ai.py
powershell -ExecutionPolicy Bypass -File .\start.ps1
```

The first command is optional for graph-only usage. Open http://127.0.0.1:8000. Only setup installs packages; normal startup never reinstalls them. Alternatively use `.venv\Scripts\python.exe app.py`. On Linux/macOS create a Python 3.12 virtual environment, install requirements.txt, copy .env.example to .env, and run `python app.py`. Keep the server bound to loopback; it has no multi-user authentication.

## Semantics and limitations

Normal offsets are encoded in baseline dates and propagate full delay. A positive buffer is only supported when a bounded explicit affirmative schedule-float allowance of matching size is found in both the target clause quotation and the relationship explanation. The limited English grammar is conservative, not a general legal language interpreter. AI-extracted unsupported buffers become zero; review these defaults, dates, amounts, and edges before approval. Manual imports reject unsupported positive buffers. The fictional buffered example includes an explicit float sentence in its source evidence. The draft UI permits editing relationship buffers and explanations before JSON approval. Evidence matching does not establish legal interpretation, financial accuracy, or the authenticity of manually imported text. No general legal rule engine or OCR. Review actual agreements with qualified counsel before real use.

The AI investigator accepts explicitly stated numeric day counts in current or recent user questions for simulation tools, with a prompt to clarify ambiguous scenarios. This is a limited guardrail, not full conversation-state or legal validation. Penalty grace does not imply permission to breach deadlines. No-key use stays retrieval-only; provider failures are displayed as friendly errors. Provider calls can incur cost.

## Recorded evaluation

`rag_results.json` contains the previous actual Gemini/native Relate run supplied by the entrant: 9 fictional questions, 27 generated answers, equal six-clause evidence budget. Mean retrieval and citation recall: keyword 94.44%, vector 96.30%, hybrid 100%. The vector baseline uses hashed-token vectors; the benchmark measures coverage, not legal or overall answer accuracy. Do not rerun the live benchmark just to view the dashboard.

## Relate and graph mechanics
Native engine pinned to 1.4.0. Clause nodes and TRIGGERS edges with parameterized Cypher; a dedicated worker owns the connection. Single-file `.rl` persistence in `workspace/native`; manifest restores the current graph and history. Native graph neighbor queries drive deterministic multi-hop propagation; Python computes max converging delay, buffers, grace and caps with Decimal. USD only. DAGs only. No arbitrary Cypher input. Native full-text and vector indexes are initialized on first retrieval, using documented SEARCH clauses; reciprocal rank fusion happens in Python. The 128-dimensional deterministic hashed-token vectors are lexical, not pretrained semantic embeddings. Graph expansion adds downstream evidence. If the native indexing operation fails the method is explicitly labeled as fallback; native test checks that indexes really execute. No silent claim of native retrieval. Official reference: https://relatedb.ai/docs/guides/cypher/full-text-and-hybrid-search/ (recorded examples for 1.4.0).

## MCP integration
Option A: app-specific read-only tools via MCP stdio. Start app on default port 8000, then install `requirements-mcp.txt` and use this MCP client configuration (replace absolute paths):
```json
{"mcpServers":{"clausecascade":{"command":"C:/path/clauseCascade/.venv/Scripts/python.exe","args":["C:/path/clauseCascade/mcp_server.py"]}}}
```
Tools: portfolio, search_evidence, compare_delay. They call local HTTP endpoints and do not modify graph or history. MCP SDK is optional. For a real local protocol test, keep the app running and execute `python mcp_smoke.py` in a second terminal. The smoke test verifies initialization, tool discovery, all three tools and unchanged history. The app-specific MCP smoke test passed locally. The official native CLI connection is a separate optional workflow.

Option B: Relate's native MCP server: install the official CLI from https://relatedb.ai/docs/get-started/install/, stop the application to release the single-file write lock, find the actual filename in Developer console or `workspace/native/current.json`, then run:
```powershell
relate serve --mcp stdio --database "workspace/native/ACTUAL_FILE.rl" --read-only
```
Configure your MCP host to run this command. This exposes native read-only Cypher/schema tools; no app code required. Do not point at a live writer for a single-file store. Reference: https://relatedb.ai/docs/guides/agents/connect-over-mcp/.

## Demonstration
1. Default portfolio: 15-day production delivery delay → $5,000 potential charge, $80,000 payment postponed. Inspect evidence and compare alternative delays.
2. Load buffered example to show schedule float. Load enterprise portfolio for 31 provisions across multiple fictional agreements (23 dependencies); search/filter nodes, zoom and drag canvas.
3. Open Contract library and use fictional sample agreements with AI configured. Review draft before import. Export active JSON first if you need a backup.
4. Investigator: ask “What happens if production delivery is delayed by 15 days?” Inspect tool activity and source evidence.
5. Evaluation: run keyword/vector/graph-expanded evidence retrieval comparison on authored cases. Developer console shows engine and persistent file.

## Reproducible testing
```powershell
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe benchmark.py
.\.venv\Scripts\python.exe rag_benchmark.py
```
Optional generated-answer citation benchmark (27 paid model calls, fictional evidence only): `python rag_benchmark.py --generate`. This compares citation overlap across retrieval strategies, not legal or answer accuracy. The previous measured run is bundled; rerunning writes rag_run_latest.json by default; the recorded result stays intact. The native retrieval test must pass before claiming native hybrid retrieval. Preview-only checks use `--preview` and requirements-preview.txt.

Browser suite:
```powershell
.\.venv\Scripts\python.exe -m pip install -r requirements-browser.txt
.\.venv\Scripts\python.exe -m playwright install chromium
.\.venv\Scripts\python.exe browser_test.py
```
Runs an isolated preview instance on port 8765 and tests eight screens, empty input, retrieval, simulation, comparison, enterprise loading, evaluation, graph search, upload validation and dialog behavior. The responsive suite separately checks all eight views at five viewport widths. For a native UI check, start the app normally and repeat the same workflows. CI runs native unit tests plus Chromium smoke tests. See verification.txt for recorded local results.

## Submission and scope
Public repository, topic `relate`, optional `relate-neo4j-hackathon`, original work, setup, working demo and <=2-minute public video. Disclose significant AI-assisted coding, UI, sample content and documentation. Fictional datasets authored for this project, not actual legal agreements. Review third-party dependency licenses and official rules. Core frontend remains HTML/CSS/JS with custom SVG logo and graph; no React or LangGraph dependency. AI agent uses explicit function-calling orchestration instead. No production auth, OCR, semantic embedding model, general legal rule interpreter, or independent legal benchmark. Native indexing, live provider requests and app-specific MCP handshake were verified locally. See verification.txt for executed tests. Keep private keys, workspace data and real contracts out of GitHub. Stop server before copying an inspectable fictional `.rl` sample; do not commit private workspace files.
