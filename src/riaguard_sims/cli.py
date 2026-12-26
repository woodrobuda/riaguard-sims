# Copyright 2026 Roy Woods
# SPDX-License-Identifier: Apache-2.0
"""Command line for the simulation driver."""

from __future__ import annotations

import argparse
import json
import shlex
import subprocess
import sys
from pathlib import Path

from riaguard_sims.compare import diff_values
from riaguard_sims.config import load_config
from riaguard_sims.docxgen import markdown_to_docx
from riaguard_sims.pin import RIAGUARD_COMMIT
from riaguard_sims.render import render_markdown, render_transcript, result_to_json
from riaguard_sims.report import (
    build_payload,
    compact_timelines,
    summaries_differ,
    write_charts,
    write_html,
    write_results_md,
)
from riaguard_sims.rule import load_rule
from riaguard_sims.rules_apply import list_alternative_rules
from riaguard_sims.scenarios import run_scenario
from riaguard_sims.selection import prepare_selection, score_grid
from riaguard_sims.study import run_study
from riaguard_sims.tolerances import tolerance_for


SCENARIOS = ("business", "retiree")


def _write_scenario(result, out_dir: Path) -> Path:
    dest = out_dir / result.scenario_id
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "narrative.md").write_text(render_markdown(result), encoding="utf-8")
    (dest / "transcript.txt").write_text(render_transcript(result), encoding="utf-8")
    payload = result_to_json(result)
    (dest / "result.json").write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return dest


def compare_scenario(scenario_id: str, config) -> dict:
    """Run the scenario on Python, replay each request on Rust, and compare."""
    reference = run_scenario(scenario_id, config.client("python"))
    rust = config.client("rust")
    steps = []
    for step in reference.steps:
        atol, rtol = tolerance_for(step.op)
        try:
            other = rust.call(step.op, step.args, check=False)
        except Exception as exc:  # noqa: BLE001 — recorded in the compare report
            steps.append({
                "id": step.id,
                "op": step.op,
                "atol": atol,
                "rtol": rtol,
                "match": False,
                "error": str(exc),
                "differences": [],
            })
            continue
        differences = diff_values(step.response, other, step.op)
        steps.append({
            "id": step.id,
            "op": step.op,
            "atol": atol,
            "rtol": rtol,
            "match": not differences and bool(step.response.get("ok")) and bool(other.get("ok")),
            "python_ok": step.response.get("ok"),
            "rust_ok": other.get("ok"),
            "python_engine": step.response.get("engine"),
            "rust_engine": other.get("engine"),
            "differences": differences,
            "truncated": len(differences) >= 25,
        })
    matched = sum(1 for row in steps if row["match"])
    report = {
        "scenario": scenario_id,
        "reference_engine": "python",
        "other_engine": "rust",
        "riaguard_commit": RIAGUARD_COMMIT,
        "tolerances": "riaguard docs/PARITY.md; the engine field is ignored at every level",
        "steps": steps,
        "matched": matched,
        "differed": len(steps) - matched,
        "ok": matched == len(steps) and len(steps) > 0,
    }
    return reference, report


def render_compare(report: dict) -> str:
    lines = [
        f"# Compare {report['scenario']}: Python reference vs Rust",
        "",
        "Not financial advice. This report only checks whether the two CLIs agree. It does not place orders.",
        "",
        f"Pinned riaguard commit: `{report['riaguard_commit']}`.",
        "",
        report["tolerances"] + ".",
        "",
        f"Steps matched: {report['matched']}. Steps that differed: {report['differed']}.",
        "",
    ]
    for row in report["steps"]:
        status = "match" if row["match"] else "DIFFER"
        lines.append(
            f"- `{row['id']}` `{row['op']}`: {status} "
            f"(atol {row['atol']}, rtol {row['rtol']})"
        )
        for diff in row.get("differences") or []:
            lines.append(f"  - `{json.dumps(diff, ensure_ascii=False)}`")
        if row.get("error"):
            lines.append(f"  - error: {row['error']}")
    lines.append("")
    if report["ok"]:
        lines.append("No differences outside the documented tolerances.")
    else:
        lines.append("One or more steps differed. The JSON report lists the paths.")
    lines.append("")
    return "\n".join(lines)


def _common() -> argparse.ArgumentParser:
    parent = argparse.ArgumentParser(add_help=False)
    parent.add_argument("--config", type=Path, help="TOML config file")
    parent.add_argument("--engine", choices=["python", "rust"], help="Which CLI runs a single scenario")
    parent.add_argument("--python-cmd", help="Command for the Python CLI (shell string or JSON list)")
    parent.add_argument("--rust-cmd", help="Command for the Rust CLI (shell string or JSON list)")
    parent.add_argument("--out", type=Path, default=Path("output"), help="Directory for narratives and JSON")
    return parent


def _build_parser() -> argparse.ArgumentParser:
    common = _common()
    parser = argparse.ArgumentParser(
        prog="riaguard-sims",
        description=(
            "Drive riaguard through its JSON CLI on synthetic scenarios. "
            "Analysis and alerts only. Not financial advice. Never places orders."
        ),
        parents=[common],
    )
    sub = parser.add_subparsers(dest="command", required=True)

    run_p = sub.add_parser("run", parents=[common], help="Run one scenario and write the narrative")
    run_p.add_argument("scenario", choices=SCENARIOS)

    cmp_p = sub.add_parser("compare", parents=[common], help="Run a scenario on Python and Rust and report differences")
    cmp_p.add_argument("scenario", choices=[*SCENARIOS, "all"])

    sub.add_parser("engines", parents=[common], help="Print the resolved CLI commands")

    doc = sub.add_parser("manual-docx", parents=[common], help="Write docs/USER_MANUAL.docx from docs/USER_MANUAL.md")
    doc.add_argument("--markdown", type=Path, default=Path("docs/USER_MANUAL.md"))
    doc.add_argument("--docx", type=Path, default=Path("docs/USER_MANUAL.docx"))

    study = sub.add_parser("study", parents=[common], help="Run the pre-registered rule on historical and random paths")
    study.add_argument("--paths", type=int, default=None, help="Random paths per scenario. Default is the pre-registered count.")
    study.add_argument("--workers", type=int, default=8)
    study.add_argument("--compare", action="store_true", help="Run Python and Rust and diff the summaries")

    select = sub.add_parser("select-rules", parents=[common], help="Score rule grids on the selection seed only")
    select.add_argument("--paths", type=int, default=None)
    select.add_argument("--workers", type=int, default=8)

    holdout = sub.add_parser("holdout", parents=[common], help="Score frozen rules on the holdout seed")
    holdout.add_argument("--workers", type=int, default=8)
    holdout.add_argument("--compare", action="store_true", help="Run Python and Rust and diff the summaries")
    holdout.add_argument("--report", type=Path, default=None, help="Also write the analysis report into this directory")

    report = sub.add_parser("analysis-report", parents=[common], help="Write the analysis report from holdout JSON")
    report.add_argument("--results", type=Path, required=True)

    validate = sub.add_parser("validate", parents=[common], help="Run the two presentation validation examples")
    validate.add_argument("--report", type=Path, default=None, help="Also write docs/VALIDATION_REPORT and charts")
    return parser


def _freeze_commit() -> str:
    root = Path(__file__).resolve().parents[2]
    status = subprocess.check_output(
        ["git", "status", "--porcelain", "--", "config/rules_frozen.json"],
        cwd=root,
        text=True,
    )
    if status.strip():
        raise SystemExit("config/rules_frozen.json must be committed before a holdout is scored")
    commit = subprocess.check_output(
        ["git", "log", "-1", "--format=%H", "--", "config/rules_frozen.json"],
        cwd=root,
        text=True,
    ).strip()
    if not commit:
        raise SystemExit("config/rules_frozen.json has no commit")
    return commit


def _holdout(config, args) -> int:
    from riaguard_sims.analysis import load_results, render_summary, write_analysis
    from riaguard_sims.campaign import compare_holdouts, explorer_payload, load_frozen, report_results, run_holdout

    commit = _freeze_commit()
    engines = ["python", "rust"] if args.compare else [config.engine]
    by_engine = {}
    for name in engines:
        print(f"holdout engine={name}", flush=True)
        by_engine[name] = run_holdout(config.client(name), args.workers)
    published_name = "python" if "python" in by_engine else config.engine
    differences = []
    if args.compare:
        differences = compare_holdouts(by_engine["python"], by_engine["rust"])
    compare = {"compare_ok": not differences, "differences": differences}
    results = report_results(by_engine[published_name], load_frozen(), commit, compare)
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    results_path = out / "holdout_results.json"
    results_path.write_text(json.dumps(results, indent=2) + "\n", encoding="utf-8")
    loaded = load_results(results_path)
    (out / "RESULTS.md").write_text(render_summary(loaded), encoding="utf-8")
    payload = explorer_payload(by_engine[published_name], commit)
    compact_timelines(payload)
    write_html(payload, out / "explorer.html")
    report = {
        "ok": compare["compare_ok"],
        "differences": differences,
        "riaguard_commit": RIAGUARD_COMMIT,
        "freeze_commit": commit,
        "selection_seed": loaded["selection_seed"],
        "holdout_seed": loaded["holdout_seed"],
        "paths": loaded["holdout_paths"],
        "engine": published_name,
    }
    (out / "compare_holdout.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    print(results_path)
    print(out / "explorer.html")
    if args.report is not None:
        written = write_analysis(loaded, args.report)
        for path in written.values():
            print(path)
    return 0 if compare["compare_ok"] else 1


def _analysis_report(args) -> int:
    from riaguard_sims.analysis import load_results, write_analysis

    written = write_analysis(load_results(args.results), args.out)
    for path in written.values():
        print(path)
    return 0


def _select_rules(config, args) -> int:
    client = config.client()
    protocol, prepared = prepare_selection(client, args.workers, args.paths)
    if protocol["holdout_seed"] in {row["seed"] for rows in prepared.values() for row in rows}:
        raise SystemExit("holdout seed leaked into the selection paths")
    ranking = []
    for rule in list_alternative_rules():
        print(f"scoring {rule['id']}", flush=True)
        ranking.extend(score_grid(prepared, rule))
    chosen = {}
    for rule in list_alternative_rules():
        points = [row for row in ranking if row["rule"] == rule["id"]]
        chosen[rule["id"]] = points[0]
    payload = {"protocol": protocol, "ranking": ranking, "chosen": chosen, "engine": client.name}
    args.out.mkdir(parents=True, exist_ok=True)
    dest = args.out / "selection.json"
    dest.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    print(dest)
    for rule_id, row in chosen.items():
        print(f"chosen {rule_id} {row['point']} score={row['score']:.2f}", flush=True)
    return 0


def _study(config, args) -> int:
    rule = load_rule()
    if args.paths is not None:
        rule = json.loads(json.dumps(rule))
        rule["random_paths"]["count"] = args.paths
    engines = ["python", "rust"] if args.compare else [config.engine]
    by_engine: dict[str, dict] = {}
    for name in engines:
        client = config.client(name)
        by_engine[name] = {}
        for scenario in SCENARIOS:
            print(f"study {scenario} engine={name} paths={rule['random_paths']['count']}", flush=True)
            by_engine[name][scenario] = run_study(
                client, scenario, paths=rule["random_paths"]["count"], workers=args.workers, rule=rule,
            )
    reference_name = "python" if "python" in by_engine else config.engine
    payload = build_payload(rule, [by_engine[reference_name][name] for name in SCENARIOS])
    out = args.out
    out.mkdir(parents=True, exist_ok=True)
    html_path = out / "explorer.html"
    compact_timelines(payload)
    write_html(payload, html_path)
    write_results_md(payload, out / "RESULTS.md")
    charts = write_charts(payload, out / "charts")
    print(html_path)
    for chart in charts:
        print(chart)
    if args.compare:
        problems = []
        for scenario in SCENARIOS:
            problems.extend(summaries_differ(
                by_engine["python"][scenario]["summaries"],
                by_engine["rust"][scenario]["summaries"],
            ))
        report = {
            "ok": not problems,
            "differences": problems,
            "riaguard_commit": RIAGUARD_COMMIT,
            "rule_commit": payload["rule_commit"],
            "seed": payload["seed"],
            "paths": rule["random_paths"]["count"],
        }
        (out / "compare.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
        print(out / "compare.json")
        return 1 if problems else 0
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = _build_parser()
    args = parser.parse_args(argv)
    config = load_config(
        config_path=args.config,
        engine=args.engine,
        python_cmd=args.python_cmd,
        rust_cmd=args.rust_cmd,
    )
    if args.command == "engines":
        print(f"engine={config.engine}")
        print(f"python={shlex.join(config.python_command)}")
        print(f"rust={shlex.join(config.rust_command)}")
        print(f"riaguard_commit={RIAGUARD_COMMIT}")
        if config.config_path:
            print(f"config={config.config_path}")
        return 0
    if args.command == "manual-docx":
        markdown_to_docx(args.markdown.read_text(encoding="utf-8"), args.docx)
        print(args.docx)
        return 0
    if args.command == "select-rules":
        return _select_rules(config, args)
    if args.command == "holdout":
        return _holdout(config, args)
    if args.command == "analysis-report":
        return _analysis_report(args)
    if args.command == "validate":
        from riaguard_sims.validation.run import run_validation

        run_validation(config.client(), args.out, args.report)
        print(args.out / "results.json")
        print(args.out / "explorer.html")
        return 0
    if args.command == "study":
        return _study(config, args)
    if args.command == "run":
        result = run_scenario(args.scenario, config.client())
        dest = _write_scenario(result, args.out)
        print(dest / "narrative.md")
        return 0
    ids = list(SCENARIOS) if args.scenario == "all" else [args.scenario]
    failed = False
    for scenario_id in ids:
        reference, report = compare_scenario(scenario_id, config)
        _write_scenario(reference, args.out)
        dest = args.out / "compare"
        dest.mkdir(parents=True, exist_ok=True)
        (dest / f"{scenario_id}.json").write_text(
            json.dumps(report, indent=2, ensure_ascii=False) + "\n", encoding="utf-8"
        )
        (dest / f"{scenario_id}.md").write_text(render_compare(report), encoding="utf-8")
        print(dest / f"{scenario_id}.md")
        if not report["ok"]:
            failed = True
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
