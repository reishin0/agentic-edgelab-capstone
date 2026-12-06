# Copyright (c) 2026 Reishin. All rights reserved.

"""Opt-in Checkpoints 1.1-4.1 integration entry point."""

import argparse
from dataclasses import asdict
from importlib.util import find_spec
import json
from pathlib import Path
import sqlite3
from uuid import uuid4

from .crew_roles import CrewRoles, advisory_report
from .escalation import escalation_for
from .graph import build_graph
from .history import FrozenHistory
from .journal import Journal
from .methods import CORPUS, CORPUS_SHA256, NAMESPACE, PineconeMethods, local_notes
from .model_settings import local_catalog, openrouter_adviser
from .providers import LMStudio, ProviderError, read_env
from .reporting import report_from_journal
from .research import ResearchService, validate_id
from .stat_tools import CASES


ROOT = Path(__file__).resolve().parent.parent
JOURNAL_PATH = ROOT / "runtime" / "edgelab.sqlite"
DEMO_JOURNAL_PATH = Path("runtime") / "demo.sqlite"
LOCAL_PLANNER_SETTINGS = ROOT / "providers.env"


def run_demo(journal_path: Path, case: str) -> None:
    if case not in CASES:
        raise ValueError("The demo can auto-approve only bundled synthetic cases")

    database_path = journal_path.absolute()
    sidecars = (database_path.with_name(database_path.name + suffix)
                for suffix in ("-journal", "-wal", "-shm"))
    if any(path.exists() or path.is_symlink() for path in (database_path, *sidecars)):
        raise ValueError("The demo requires a fresh journal. Choose a new --journal path.")

    for module in ("langgraph", "langchain_core", "langsmith", "statsmodels"):
        if find_spec(module) is None:
            raise ModuleNotFoundError(name=module)
    from langsmith import tracing_context

    database_path.parent.mkdir(parents=True, exist_ok=True)
    try:
        with database_path.open("xb"):
            pass
    except FileExistsError as error:
        raise ValueError("The demo requires a fresh journal. Choose a new --journal path.") from error

    run_id = str(uuid4())
    graph = build_graph(ResearchService(Journal(database_path)), local_notes, use_model_critic=False)
    with tracing_context(enabled=False):
        plan = graph.invoke({"mode": "plan", "run_id": run_id, "case": case, "backend": "local"})["output"]
        if not plan["candidates"]:
            raise ValueError("The demo found no approvable protocol")
        candidate = plan["candidates"][0]
        protocol = candidate["protocol"]
        if protocol.get("case") != case or "history" in protocol:
            raise ValueError("The demo can auto-approve only bundled synthetic cases")
        graph.invoke({"mode": "execute", "run_id": run_id, "digest": candidate["digest"]})

    result = report_from_journal(Journal(database_path, read_only=True), run_id)
    report_path = journal_path.with_name(f"{journal_path.stem}-{run_id}.json")
    with report_path.open("x", encoding="utf-8") as output:
        output.write(json.dumps(result, indent=2, allow_nan=False) + "\n")

    report = result["report"]
    evidence_refs = ", ".join(report["evidence_refs"]) or "none"
    print(f"Run ID: {run_id}\nVerdict: {report['verdict']}\nReason: {report['reason']}\n"
          f"Evidence refs: {evidence_refs}\nJSON: {report_path}")


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal", type=Path,
                        help="Use a separate EdgeLab journal (demo default: runtime/demo.sqlite)")
    parser.add_argument("--settings-file", type=Path,
                        help="Choose a private provider configuration file")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("corpus", help="Show the eight public notes and the exact review digest")
    demo = commands.add_parser("demo", help="Run and auto-approve a bundled synthetic case offline")
    demo.add_argument("--case", choices=CASES, default="shared-trend", help="Bundled fixture (default: shared-trend)")
    demo.add_argument("--no-model", action="store_true", help="The demo always runs without model advice")
    seed = commands.add_parser("seed-pinecone", help="Upsert the reviewed public corpus into an existing index")
    seed.add_argument("--approve-corpus", required=True)
    seed.add_argument("--allow-provider-io", action="store_true")
    plan = commands.add_parser("plan", help="Plan without accessing series values")
    data = plan.add_mutually_exclusive_group()
    data.add_argument("--case", choices=CASES)
    data.add_argument("--history-manifest", type=Path, help="JSON manifest for a frozen in-sample CSV")
    plan.add_argument("--retrieval", choices=("local", "pinecone"), default="local")
    advisers = plan.add_mutually_exclusive_group()
    advisers.add_argument("--lm-studio", action="store_true")
    advisers.add_argument("--openrouter", action="store_true", help="Opt into OpenRouter Planner advice")
    advisers.add_argument("--no-model", action="store_true", help="Plan without model advice")
    plan.add_argument("--model-id", help="Exact loaded LM Studio or OpenRouter model ID")
    plan.add_argument("--allow-paid-model", action="store_true", help="Opt into paid OpenRouter routes")
    plan.add_argument("--model-critic", action="store_true",
                      help="Opt into an additional advisory model Critic; requires a separately qualified model")
    plan.add_argument("--allow-provider-io", action="store_true")
    plan.add_argument("--crewai", action="store_true", help="Run model planning roles as CrewAI tasks")
    for action in ("execute", "show", "report", "escalation"):
        entry = commands.add_parser(action)
        entry.add_argument("--run", required=True, type=validate_id)
        if action == "execute":
            entry.add_argument("--approve", required=True, help="Exact displayed protocol digest")
            entry.add_argument("--history-manifest", type=Path, help="The same manifest used to plan a historical run")
        elif action == "report":
            entry.add_argument("--crewai", action="store_true", help="Add advisory report presentation metadata")
            entry.add_argument("--allow-provider-io", action="store_true")
    args = parser.parse_args()
    journal_path = args.journal or (DEMO_JOURNAL_PATH if args.command == "demo" else JOURNAL_PATH)
    settings_path = args.settings_file or ROOT / ".env"
    try:
        if args.command == "demo":
            if args.settings_file is not None:
                parser.error("The synthetic demo does not accept provider settings")
            run_demo(journal_path, args.case)
            return
        if args.command == "corpus":
            result = {"namespace": NAMESPACE, "sha256": CORPUS_SHA256, "notes": [asdict(note) for note in CORPUS]}
        elif args.command == "seed-pinecone":
            if not args.allow_provider_io:
                parser.error("Pinecone access requires --allow-provider-io")
            settings = read_env(settings_path)
            pinecone = PineconeMethods(settings.get("PINECONE_INDEX_HOST", ""), settings.get("PINECONE_API_KEY", ""))
            result = {"namespace": NAMESPACE, "upserted": pinecone.seed(args.approve_corpus)}
        else:
            if args.command != "plan" and not journal_path.is_file():
                parser.error("No EdgeLab run journal exists")
            if args.command in ("show", "report", "escalation"):
                journal = Journal(journal_path, read_only=True)
                result = (report_from_journal(journal, args.run) if args.command != "show" else
                          {"run_id": args.run, "events": journal.events(args.run)})
                if args.command == "escalation":
                    result = {"run_id": args.run, "escalation": escalation_for(result)}
                if args.command == "report" and args.crewai:
                    if not args.allow_provider_io:
                        parser.error("CrewAI reporting requires --allow-provider-io")
                    model = LMStudio.from_settings(read_env(settings_path))
                    result = advisory_report(result, CrewRoles(model))
            else:
                retrieve, model = local_notes, None
                use_model_critic, adviser_provider = False, None
                if args.command == "plan":
                    if args.crewai and not args.lm_studio:
                        parser.error("--crewai planning requires --lm-studio")
                    if args.model_critic and not args.lm_studio:
                        parser.error("--model-critic requires --lm-studio")
                    if args.model_id is not None and not (args.lm_studio or args.openrouter):
                        parser.error("--model-id requires --lm-studio or --openrouter")
                    if args.openrouter and not args.model_id:
                        parser.error("--openrouter requires an exact --model-id")
                    if args.allow_paid_model and not args.openrouter:
                        parser.error("--allow-paid-model requires --openrouter")
                    use_model_critic = args.model_critic
                    explicit_provider = args.lm_studio or args.openrouter or args.retrieval == "pinecone"
                    if explicit_provider and not args.allow_provider_io:
                        parser.error("Provider access requires --allow-provider-io")
                    if args.settings_file is not None and (explicit_provider or not args.no_model) and not settings_path.is_file():
                        parser.error("--settings-file must name an existing file")
                    settings = read_env(settings_path) if explicit_provider and settings_path.is_file() else {}
                    default_settings = None
                    if not (args.lm_studio or args.openrouter or args.no_model):
                        default_path = args.settings_file or LOCAL_PLANNER_SETTINGS
                        if default_path.is_file():
                            local_settings = settings if explicit_provider and default_path == settings_path else read_env(default_path)
                            if local_settings.get("LM_STUDIO_AUTO_USE") == "1":
                                default_settings = local_settings
                    local_default = default_settings is not None
                    if explicit_provider or local_default:
                        if args.retrieval == "pinecone":
                            retrieve = PineconeMethods(
                                settings.get("PINECONE_INDEX_HOST", ""), settings.get("PINECONE_API_KEY", ""),
                            ).retrieve
                        if args.lm_studio or local_default:
                            model_settings = default_settings if local_default else settings
                            model = LMStudio.from_settings(model_settings, planner_model=args.model_id)
                            if args.model_id is not None or local_default or model.planner_profile:
                                model_id = model.models.get("planner")
                                if not model_id:
                                    parser.error("Configure an exact LM Studio Planner model ID")
                                catalog = local_catalog(model_settings, allow_provider_io=True)
                                if model_id not in catalog["loaded_ids"]:
                                    parser.error("Load the selected LM Studio model before planning")
                            adviser_provider = "lm_studio"
                            if args.crewai:
                                model = CrewRoles(model)
                        if args.openrouter:
                            model = openrouter_adviser(settings, args.model_id, allow_provider_io=True,
                                                       free_only=not args.allow_paid_model)
                            adviser_provider = "openrouter"
                    case = None if args.history_manifest else args.case or CASES[0]
                    state = {"mode": "plan", "run_id": str(uuid4()), "case": case, "backend": args.retrieval}
                else:
                    state = {"mode": "execute", "run_id": args.run, "digest": args.approve}
                history = FrozenHistory.open(args.history_manifest) if args.history_manifest else None
                service = ResearchService(Journal(journal_path), history=history)
                graph = build_graph(service, retrieve, model, use_model_critic=use_model_critic,
                                    adviser_provider=adviser_provider)
                from langsmith import tracing_context

                with tracing_context(enabled=False):
                    result = graph.invoke(state)["output"]
    except ModuleNotFoundError as error:
        if args.command == "demo" and error.name in {"langgraph", "langchain_core", "langsmith", "statsmodels"}:
            parser.exit(2, 'The demo needs the research extra. Install it with: python -m pip install -e ".[research]"\n')
        if error.name == "langgraph":
            parser.exit(2, "LangGraph is not installed; install the research extra in an isolated environment.\n")
        raise
    except (OSError, ProviderError, RuntimeError, ValueError, sqlite3.Error) as error:
        parser.exit(2, f"EdgeLab: {error}\n")
    print(json.dumps(result, indent=2, allow_nan=False))


if __name__ == "__main__":
    main()
