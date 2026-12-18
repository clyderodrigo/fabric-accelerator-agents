"""Run the whole developer\\ chain on the two examples and write the output files only (no deploy, no Fabric call).

  python developer/examples/run_examples.py [--out-root <folder>]      # default: developer/examples (writes <example>/output/...)
Examples: builder_example (the builder's templates/catalogue.example.json, byte-identical copy) and chemical_sales (the Sales KPIs of a reference suite, in the profiler catalogue format).
Refuses to overwrite: pass a new --out-root (or a new timestamped folder) to run again.
"""
import argparse
import io
import json
import sys
from contextlib import redirect_stdout
from pathlib import Path

HERE = Path(__file__).resolve().parent
DEV = HERE.parent
sys.path.insert(0, str(DEV))
from common import catalogue as C, config as CFG  # noqa: E402
from model_addons import gen_measures  # noqa: E402
from reports import build_report, render_mock  # noqa: E402
from agents import gen_instructions, select_datasource  # noqa: E402
from checks import run_all, list_bindings  # noqa: E402


def builder_recipe_baseline(cat):
    """Emulation of data-agent-builder.md step 1 as written today (Role / Style / Business questions / Rules). For before/after only."""
    p, i = cat["process"], cat.get("industry", "")
    t = [f"Role: you are the analyst for {p} in {i} using the {p} Analytics model.",
         "Style: start with a 2-3 line at-a-glance summary with the key numbers; suggest a suitable visual (bar for comparison, line for trend, table for detail); end with 2-3 recommended follow-up analyses.",
         "Business questions:"]
    for s in cat["stages"]:
        for q in s["questions"]:
            t.append(f"- {q['id']} {q['text']} Measures: {', '.join(q['kpis'])}. Group by: {', '.join(c['attribute'] for c in q.get('cutBy', []))}.")
            t += [f"  - Example: What is {k}?" for k in q["kpis"][:2]]
    t.append("Rules: use only the model; do not guess; if data is missing say so; use the time intelligence group for MTD/YTD/PY comparisons.")
    return "\n".join(t) + "\n"


def run(name, out, model_measures, samples=None, with_addons=True):
    ex = HERE / name
    out.mkdir(parents=True)
    cat = C.load(ex / "catalogue.json")
    mm = C.read_model_measures(ex / "model_measures.json")
    log = []
    log.append(f"### {name}: {len(cat['kpis'])} KPIs, {sum(len(s['questions']) for s in cat['stages'])} questions, {len(mm)} model measures")
    manifest = None
    if with_addons:
        r = gen_measures.generate(cat, mm)
        ad = out / "model_addons"
        ad.mkdir()
        gen_measures.main(["--catalogue", str(ex / "catalogue.json"), "--model-measures", str(ex / "model_measures.json"), "--out-dir", str(ad)])
        manifest = ad / "addons_manifest.json"
        log.append(f"model_addons: {len(r['emitted'])} measures emitted, {len(r['skipped'])} KPIs without a target source")
    buf = io.StringIO()
    with redirect_stdout(buf):
        res = build_report.build_reports(cat, "all", out / "reports", ex / "model_measures.json", manifest)
    log.append(buf.getvalue().strip())
    # layout mocks (scorecard + hybrid overview + one performance page)
    smp = json.loads((ex / "render_samples.json").read_text(encoding="utf-8")) if (ex / "render_samples.json").exists() else {}
    for kind, path, _ in res:
        if kind in ("scorecard", "hybrid", "performance"):
            for p in render_mock_pages(path, out / "renders" / kind, smp, None):
                log.append(f"render: {p.relative_to(out)}")
        (out / "bindings").mkdir(exist_ok=True)
        (out / "bindings" / f"{path.name}.md").write_text(list_bindings.to_markdown(path, cat), encoding="utf-8")
    # agent
    acfg = ex / "agent_config.json"
    win = ex / "data_window.json"
    r = gen_instructions.generate(cat, mm, set(json.loads(manifest.read_text())["emitted"]) if manifest else None, CFG.agent_cfg(acfg if acfg.exists() else None),
                                  json.loads(win.read_text(encoding="utf-8")) if win.exists() else None)
    ag = out / "agent"
    ag.mkdir()
    (ag / "instructions.md").write_text(r["text"], encoding="utf-8", newline="\n")
    (ag / "agent_questions.json").write_text(json.dumps(r["questions"], indent=1, ensure_ascii=False), encoding="utf-8")
    (ag / "test_questions.md").write_text("# Test questions\n\n| Check | Question |\n|---|---|\n" + "\n".join(f"| {t['check']} | {t['question']} |" for t in r["tests"]) + "\n", encoding="utf-8")
    (ag / "instructions.before_builder_recipe.md").write_text(builder_recipe_baseline(cat), encoding="utf-8")
    (ag / "agent_build.json").write_text(json.dumps(r["report"], indent=1, ensure_ascii=False), encoding="utf-8")
    log.append(f"agent: instructions.md {r['report']['characters']} chars (builder recipe baseline {len(builder_recipe_baseline(cat))} chars), trims {[t[0] for t in r['report']['trims']] or 'none'}")
    # H5 datasource selection on a synthetic datasource definition
    ds = ag / "datasource.sample_in.json"
    select_datasource.main(["--catalogue", str(ex / "catalogue.json"), "--make-sample", str(ds), "--model-measures", str(ex / "model_measures.json")])
    buf = io.StringIO()
    with redirect_stdout(buf):
        select_datasource.main(["--catalogue", str(ex / "catalogue.json"), "--datasource", str(ds), "--out", str(ag / "datasource.selected.json"),
                                "--model-measures", str(ex / "model_measures.json"), "--report", str(ag / "datasource.selection.md")])
    log.append("datasource selection: " + buf.getvalue().split("\n")[0])
    # checks: against the model AS IT WILL BE after the pipeline's modeller appended the addons (the real flow re-reads the deployed model)
    merged = out / "model_measures.after_addons.json"
    merged.write_text(json.dumps(sorted(set(mm) | (set(json.loads(manifest.read_text())["emitted"]) if manifest else set())), indent=1, ensure_ascii=False), encoding="utf-8")
    buf = io.StringIO()
    with redirect_stdout(buf):
        code = run_all.main(["--catalogue", str(ex / "catalogue.json"), "--model-measures", str(merged), "--reports", str(out / "reports"),
                             "--instructions", str(ag / "instructions.md"), "--validator"])
    (out / "check_results.txt").write_text(buf.getvalue(), encoding="utf-8")
    log.append(buf.getvalue().strip().split("\n")[-1] + f" (exit {code}); full list: check_results.txt")
    (out / "run_log.txt").write_text("\n".join(log) + "\n", encoding="utf-8")
    print("\n".join(log))


def render_mock_pages(path, outdir, samples, contains):
    outdir.mkdir(parents=True, exist_ok=True)
    meta = Path(str(path) + ".meta") / "resolved_kpis.json"
    resolved = json.loads(meta.read_text(encoding="utf-8")) if meta.exists() else {}
    made = []
    for pj in sorted((path / "definition" / "pages").glob("*/page.json")):
        pg = json.loads(pj.read_text(encoding="utf-8"))
        if pg.get("type") == "Tooltip":
            continue
        if contains and contains not in pg["displayName"]:
            continue
        made.append(render_mock.render_page(path, pj.parent, outdir, samples, resolved, 1.0))
    return made


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--out-root")
    a = ap.parse_args(argv)
    root = Path(a.out_root) if a.out_root else HERE
    run("chemical_sales", root / "chemical_sales" / "output", None)
    run("builder_example", root / "builder_example" / "output" / "with_addons", None, with_addons=True)
    run("builder_example", root / "builder_example" / "output" / "as_is", None, with_addons=False)


if __name__ == "__main__":
    main()
