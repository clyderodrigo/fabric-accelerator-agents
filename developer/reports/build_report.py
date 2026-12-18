"""CLI + importable entry for the report generators.

  python developer/reports/build_report.py --catalogue <catalogue.json> --kind scorecard|performance|hybrid|combined|all
         --out-dir <folder> [--model-measures <list.json | tmdl file | tmdl folder>] [--addons-manifest <manifest.json>]
         [--config <reportStyle.json | CONFIG.json>] [--model-id <guid>] [--builder-repo <path>]

Importable:  from reports.build_report import build_reports ; build_reports(catalogue_path, kind, out_dir, ...)
Writes only under --out-dir (a new folder per report; an existing folder is never overwritten).
"""
import argparse
import json
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C, config as CFG  # noqa: E402
from reports import builders  # noqa: E402

KINDS = ("scorecard", "performance", "hybrid", "combined")


def build_reports(catalogue, kind, out_dir, model_measures=None, addons_manifest=None, config=None, model_id=None, repo=None, as_of=None):
    cat = catalogue if isinstance(catalogue, dict) else C.load(catalogue)
    cfg = CFG.report_cfg(config)
    if model_id:
        cfg["modelId"] = model_id
    if as_of and cfg.get("defaultYear") in (None, "latest"):
        cfg["defaultYear"] = int(str(as_of)[:4])         # detail pages: the Year slicer starts on the year of the latest data date (read from the data by the caller, never typed)
    elif cfg.get("defaultYear") == "latest":
        raise SystemExit("defaultYear 'latest' needs --as-of YYYY-MM-DD (the latest data date, e.g. the model's As-of Date)")
    mm = C.read_model_measures(model_measures) if model_measures else None
    addons = set()
    if addons_manifest:
        addons = set(json.loads(Path(addons_manifest).read_text(encoding="utf-8"))["emitted"])
    out_dir = Path(out_dir)
    results = []
    for k in (KINDS if kind == "all" else (kind,)):
        cfg_k = json.loads(json.dumps(cfg))
        name = {"scorecard": "Scorecard", "performance": "Performance", "hybrid": "Hybrid", "combined": "Scorecard x Performance"}[k]
        folder = out_dir / f"{cat['process']} {name}"
        path, ctx = builders.build(k, cat, folder, mm, addons, cfg_k, repo or CFG.REPO)
        results.append((k, path, ctx))
        print(f"[{k}] {path.name}  pages={len(list((path / 'definition' / 'pages').glob('*/page.json')))}  warnings={len(ctx.warnings)}")
        for w in ctx.warnings:
            print("   warning:", w)
    return results


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalogue", required=True)
    ap.add_argument("--kind", default="combined", choices=KINDS + ("all",))
    ap.add_argument("--out-dir", required=True)
    ap.add_argument("--model-measures")
    ap.add_argument("--addons-manifest")
    ap.add_argument("--config")
    ap.add_argument("--model-id")
    ap.add_argument("--as-of", help="latest data date YYYY-MM-DD (e.g. the model's As-of Date): the detail pages' Year slicer defaults to its year")
    ap.add_argument("--builder-repo", dest="builder_repo", help="path of the builder repo (templates/report is read from it)")
    ap.add_argument("--his-repo", dest="builder_repo", help=argparse.SUPPRESS)      # old name, kept as a hidden alias
    a = ap.parse_args(argv)
    build_reports(a.catalogue, a.kind, a.out_dir, a.model_measures, a.addons_manifest, a.config, a.model_id, a.builder_repo, a.as_of)


if __name__ == "__main__":
    main()
