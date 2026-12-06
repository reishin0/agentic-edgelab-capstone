<div align="center">

# Agentic EdgeLab

**Agents propose. Statistics decide. Every verdict has a receipt.**

[![CI](https://img.shields.io/github/actions/workflow/status/reishin0/agentic-edgelab-capstone/ci.yml?branch=main&label=CI)](https://github.com/reishin0/agentic-edgelab-capstone/actions)
![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)
[![License: proprietary](https://img.shields.io/badge/License-proprietary-555555)](LICENSE)
[![Synthetic data only in the demo](https://img.shields.io/badge/demo%20data-synthetic%20only-2e7d32)](#quickstart-60-seconds)
[![LangGraph](https://img.shields.io/badge/LangGraph-orchestration-198f79)](#how-it-works)
[![MCP](https://img.shields.io/badge/MCP-local-6657c3)](integrations/mcp_gateway/README.md)

[Quickstart](#quickstart-60-seconds) · [How it works](#how-it-works) · [Results](#results) · [Docs](#docs)

</div>

![Synthetic CLI demo showing the continue verdict, evidence references, and JSON report path](docs/img/demo.gif)

## Why EdgeLab

LLM agents can make confident calls in quant research while leaving no audit trail.
Agents propose protocols and critique evidence, while EdgeLab's LangGraph workflow places deterministic statistical execution behind an exact, SHA-bound human approval.
Every verdict links to evidence in a replayable journal.

## Highlights

- 🔐 **Approval-gated execution.** Select a saved run and approve its exact protocol SHA-256.
- 🧭 **Planner, Critic, and Reporter.** Propose a protocol, review evidence, and explain the recorded verdict.
- 📊 **Statistical tests.** Run ADF, KPSS, bidirectional Engle–Granger, and CUSUM.
- 🧾 **Evidence journal.** Inspect SQLite milestones and export a reproducibility bundle.
- 🔌 **MCP Gateway.** Read synthetic research reports and try authenticated approvals for synthetic draft saves.
- 💻 **Local model option.** Use LM Studio for advice or run the synthetic demo without a model.

## How it works

```mermaid
flowchart LR
    Q["Research question"] --> P["Planner: retrieval + Tree-of-Thought"]
    P --> S["Protocol + SHA-256"]
    S --> A["Human approval gate"]
    A --> C["Deterministic controller"]
    C --> T["Statistical tools"]
    T --> K["Critic"]
    K --> G{"Gate rules"}
    G -->|Continue to next approved step| C
    G -->|Continue, stop, revise, or unresolved verdict| R["Reporter"]
    R --> O["Report + reproducibility bundle"]
    P -.-> J[("SQLite milestone journal")]
    A -.-> J
    C -.-> J
    T -.-> J
    K -.-> J
    G -.-> J
    J -.-> R
```

## Quickstart (60 seconds)

**Python 3.11+ (tested on 3.12 and 3.13).** From the repository root, run the script for your platform.

**Windows**

```powershell
.\scripts\run_demo.bat
```

**macOS or Linux**

```bash
./scripts/run_demo.sh
```

The scripts create or reuse `.venv`, install the research extra, and run the offline shared-trend case. The command auto-approves only bundled synthetic fixtures. The command writes `runtime/demo.sqlite` and the JSON report, then the script starts the dashboard's isolated synthetic view. Use a fresh path for another CLI run, for example `python -m edgelab.capstone --journal runtime/demo-again.sqlite demo` from the demo environment.

### Sample output

```text
Run ID: <run-id>
Verdict: continue
Reason: CUSUM did not detect a break. ECM/OU are descriptive; stability and mean reversion are not established. Holdout untested.
Evidence refs: result:diagnostics, result:engle_granger, result:stability
JSON: runtime/demo-<run-id>.json
```

<details>
<summary>Run the plan, approval, and report manually</summary>

Create a virtual environment from the repository root, then activate it with `source .venv/bin/activate` on macOS or Linux, or `.\.venv\Scripts\Activate.ps1` in PowerShell.

```sh
python -m venv .venv
```

Use a new journal and replace `RUN_ID` and `PROTOCOL_SHA256` with the values from the plan.

```sh
python -m pip install -e ".[research]"
python -B -m edgelab.capstone --journal runtime/capstone-demo.sqlite plan --case shared-trend --no-model
python -B -m edgelab.capstone --journal runtime/capstone-demo.sqlite execute --run RUN_ID --approve PROTOCOL_SHA256
python -B -m edgelab.capstone --journal runtime/capstone-demo.sqlite report --run RUN_ID
```

The [synthetic example output](examples/synthetic-shared-trend.json) records the milestone evidence and verdict. For the minimal standard-library fixture, run `python -B -m edgelab` or `python -B -m edgelab --approve-fixture --fixture support`.

</details>

## Results

| Study | Observed result |
| --- | --- |
| [Offline contracts](docs/CONTRACTS.rst) | Tested authorization denials, blocking failures and evidence tampering against fixed regression criteria. |
| [Matched-budget workflow comparison](research/workflow_comparison/REPORT.md) | Over 24 blinded cases, deterministic 100%, single agent 28.13%, and CrewAI roles 30.21%. Role-based agents added only **+2.08 pp** over a single agent, below the pre-registered **10-pp** threshold. The deterministic baseline encodes the rules directly, so 100% is an upper reference, not a competitor. |
| [Independent stability validation](research/bootstrap_validation_20261114/REPORT.md) | 18,000 synthetic trials, each evaluated in three arms. The experimental bootstrap passed six stable-scenario gates and seven of twelve negative-scenario gates. EdgeLab retained CUSUM. [Aggregate results](research/bootstrap_validation_20261114/aggregate-results.json) |
| [Point-in-time discovery](research/pair_discovery/DISCOVERY_PROTOCOL_DRAFT.md) | **In progress: holdout locked and untested.** A development coverage check retained all 4,784 frozen pairs as unresolved because formation histories were incomplete. [Coverage summary](examples/development-coverage-summary.json) |

Use the [workflow comparison protocol](research/workflow_comparison/PROTOCOL.rst) to replay the stub demonstration or configure a separate local-model run. The [bootstrap protocol](research/bootstrap_validation_20261114/PROTOCOL.md) includes the self-check, synthetic study command, and ledger verification.

## Project status

EdgeLab is a capstone for the CMU Agentic AI programme. The portfolio materials use synthetic and public data only. The project has no trading or order execution path.

## Docs

Browse the [documentation index](docs/README.md) for design, integration, and test plans.

### Architecture

1. LangChain retrieves reviewed method notes. A bounded Tree-of-Thought search ranks eligible protocol branches before statistical execution. Optional Planner advice receives a blinded task and allowed choices.
2. The **LangGraph planning command** saves the candidates and exits. A separate execution command checks the operator's exact run and protocol approval, records each milestone in SQLite, and dispatches deterministic statistical tools.
3. The **Critic** reviews evidence and flags conflicts. Gate rules and the controller determine whether the workflow continues, stops, requests revision or remains unresolved.
4. The **Reporter** explains the recorded verdict from verified evidence. Optional CrewAI tasks advise on roles. The local MCP interface exposes public methods and the recorded planning trace.

The tools use statsmodels for ADF and KPSS, bidirectional Engle–Granger tests, and stability diagnostics. EdgeLab includes local method notes, optional LM Studio and OpenRouter model advice, and optional Pinecone retrieval. [Architecture](docs/ARCHITECTURE.rst) · [Message contracts](docs/CONTRACTS.rst) · [Dashboard settings](docs/DEPLOYMENT.rst)

The bundled MCP Gateway serves approved synthetic reports and supports authenticated approval, receipt reconciliation, and resume for synthetic draft saves. Scientific execution requires its own exact run and protocol approval in the EdgeLab CLI. [MCP Gateway guide](integrations/mcp_gateway/README.md)

### Dashboard and tests

Start the isolated dashboard with `python -B -m edgelab.dashboard --demo` and open the printed loopback URL. Select a saved run to see each role's recorded decisions on **Overview** and its approved series and statistical results on **Evidence**. The optional Cointegration Test console prepares a selected pair in a dedicated journal and requires exact protocol approval. [Cointegration Test console](docs/INTEGRATION.rst#cointegration-test-console)

![EdgeLab Evidence view showing synthetic series, the fitted spread, and statistical diagnostics](docs/img/dashboard.png)

Shared Trend was the only demo case to advance. It used 180 synthetic in-sample observations, with the holdout untested.

Run the core, discovery, and workflow-comparison suites from the repository root. [Test dependencies and telemetry settings](docs/DEPLOYMENT.rst)

```sh
python -B -m unittest discover -s tests
python -B -m unittest discover -s research/pair_discovery
python -B -m unittest discover -s research/workflow_comparison
```

### Use Ornith in LM Studio

Install the EdgeLab research extra, then copy the example to a new private `providers.env` file. Set `LM_STUDIO_BASE_URL` to the loopback API address, including `/v1`. Load Ornith with the exact instance ID `ornith-1.5-35b-a3b-q4-k-m`. Set `LM_STUDIO_PLANNER_MODEL` to that ID and `LM_STUDIO_PLANNER_PROFILE=ornith`. Set `LM_STUDIO_AUTO_USE=1` to make it the default for new plans. Set `LM_STUDIO_API_KEY` if the server requires it. [Provider settings example](providers.env.example)

The Ornith Planner profile uses the model chat template with temperature 0.6, top-p 0.95, top-k 20, reasoning off, and a 128-token output limit. It requests one allowed choice as a JSON object.

```sh
python -B -m edgelab.capstone --settings-file providers.env --journal runtime/ornith-demo.sqlite plan --case shared-trend
```

Add `--no-model` to disable model advice. On the regular dashboard, **Settings** offers diagnostics for LM Studio, the OpenRouter catalog, and Pinecone. Bundled notes are the default. Pinecone planning requires verified ADF, KPSS, and Engle–Granger records by exact ID. The dashboard reports semantic ranking separately. [Deployment guide](docs/DEPLOYMENT.rst)

## Roadmap

- [ ] Have two quantitative reviewers independently annotate unfamiliar synthetic and public development cases.
- [ ] Adjudicate disagreements and freeze the cases, accepted conclusions, and rubric under content digests.
- [ ] Compare workflow arms under matched evidence, tools, and model budgets.
- [ ] Pre-register the paired threshold and have reviewers score anonymized reports. [Next-stage design](research/workflow_comparison/NEXT_STAGE.rst)

## Repository map

- [edgelab/](edgelab/) contains the controller, roles, statistical tools, journal, reporting, MCP, and dashboard.
- [integrations/mcp_gateway/](integrations/mcp_gateway/) contains synthetic report and draft adapters, the bundled gateway, and loopback profiles.
- [tests/](tests/) contains offline tests and synthetic fixtures.
- [research/](research/) contains the workflow benchmark, independent bootstrap experiment, and development and holdout protocol code.
- [docs/](docs/) contains architecture, integration, deployment, and acceptance documentation.
- [scripts/](scripts/) contains demo launchers for Windows and Unix shells.

## License

Reishin publishes EdgeLab for viewing and evaluation under the [proprietary license](LICENSE).

If EdgeLab is useful, leave a star or open an issue with your feedback. [GitHub issues](https://github.com/reishin0/agentic-edgelab-capstone/issues)
