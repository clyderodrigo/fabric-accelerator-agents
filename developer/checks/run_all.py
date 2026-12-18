"""Run every standalone check for one build output.

  python developer/checks/run_all.py --catalogue C [--model-measures M] [--reports <dir with report folders>] [--instructions instructions.md] [--datasource datasource.selected.json] [--model-dir <model folder>]
Exit code 1 if any check reports an ERROR. Does not touch scripts/check_build.py (run that too).
"""
import argparse
import sys
from pathlib import Path

DEV = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(DEV))
from common import catalogue as C  # noqa: E402
from checks import check_report, check_typography, check_agent, list_bindings, check_tmdl  # noqa: E402


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--catalogue", required=True); ap.add_argument("--model-measures"); ap.add_argument("--reports"); ap.add_argument("--instructions"); ap.add_argument("--datasource")
    ap.add_argument("--validator", action="store_true"); ap.add_argument("--max-chars", type=int, default=10000); ap.add_argument("--config"); ap.add_argument("--model-dir", help="folder with the model TMDL files (definition/)")
    a = ap.parse_args(argv)
    cat = C.load(a.catalogue)
    mm = C.read_model_measures(a.model_measures) if a.model_measures else None
    errors = 0
    if a.model_dir:
        print(f"== model TMDL: {a.model_dir}")
        for lvl, m in check_tmdl.check(a.model_dir):
            print(f"  [tmdl] {lvl:5} {m}")
            errors += lvl == "ERROR"
    if a.reports:
        for rep in sorted(p for p in Path(a.reports).iterdir() if p.is_dir() and not p.name.endswith(".meta")):
            print(f"== report: {rep.name}")
            for name, res in (("report", check_report.check(rep, mm, cat, a.validator)), ("typography", check_typography.check(rep)), ("bindings", list_bindings.check(rep, cat))):
                for lvl, m in res:
                    print(f"  [{name}] {lvl:5} {m}")
                    errors += lvl == "ERROR"
    if a.instructions:
        print(f"== agent: {Path(a.instructions).name}")
        for lvl, m in check_agent.check(Path(a.instructions).read_text(encoding="utf-8"), cat, mm, a.max_chars, check_agent.configured_report_name(a.config)):
            print(f"  [agent] {lvl:5} {m}")
            errors += lvl == "ERROR"
    if a.instructions and a.datasource:
        import json
        for lvl, m in check_agent.check_selection(Path(a.instructions).read_text(encoding="utf-8"), cat, json.loads(Path(a.datasource).read_text(encoding="utf-8-sig")), mm):
            print(f"  [agent-selection] {lvl:5} {m}")
            errors += lvl == "ERROR"
    print(f"\nTOTAL: {errors} error(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
