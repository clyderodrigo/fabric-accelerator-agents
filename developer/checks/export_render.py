"""REAL render check: export a deployed report page to PNG through the Power BI REST API (ExportTo) so it can be compared with a live
report. The layout mock (reports/render_mock.py) is a preview only; this is the check that shows what Power BI really draws.

  python developer/checks/export_render.py --workspace <workspace id> --report <report id> --page <page name> --out <new png path>
         [--filter "Date/Year eq 2026"] [--compare <other png>]  [--tenant-login]

No ids are stored here: they are arguments. Read-only for the report (the call only creates an export job). The Power BI token comes from the
Azure CLI session (`az account get-access-token`). PNG is tried first; if the service refuses PNG for the capacity, PDF is exported and converted
to PNG with PyMuPDF (fitz). The output file must not exist (nothing is overwritten).
--compare writes a side-by-side image (this render | the other) next to --out, for example the same page of the live report.
"""
import argparse
import json
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path


def token():
    r = subprocess.run(["az.cmd" if sys.platform == "win32" else "az", "account", "get-access-token", "--resource",
                        "https://analysis.windows.net/powerbi/api", "--query", "accessToken", "-o", "tsv"], capture_output=True, text=True)
    t = r.stdout.strip()
    if not t:
        raise SystemExit("no Power BI token: run `az login` (the tenant that hosts the workspace)")
    return t


def export_page(workspace, report, page, out, flt=None, poll=8, tries=90):
    out = Path(out)
    if out.exists():
        raise SystemExit(f"refusing to overwrite {out}")
    H = {"Authorization": "Bearer " + token(), "Content-Type": "application/json"}
    base = f"https://api.powerbi.com/v1.0/myorg/groups/{workspace}/reports/{report}"

    def call(url, body=None, raw=False):
        req = urllib.request.Request(url, data=json.dumps(body).encode() if body is not None else None, headers=H, method="POST" if body is not None else "GET")
        with urllib.request.urlopen(req, timeout=300) as resp:
            return resp.read() if raw else json.load(resp)

    for fmt in ("PNG", "PDF"):
        cfg = {"pages": [{"pageName": page}]}
        if flt:
            cfg["reportLevelFilters"] = [{"filter": flt}]
        try:
            job = call(base + "/ExportTo", {"format": fmt, "powerBIReportConfiguration": cfg})
        except urllib.error.HTTPError as e:
            print(fmt, "refused", e.code, e.read()[:200])
            continue
        st = {}
        for _ in range(tries):
            time.sleep(poll)
            st = call(f"{base}/exports/{job['id']}")
            if st["status"] in ("Succeeded", "Failed"):
                break
        print(fmt, "export", st.get("status"), st.get("error"))
        if st.get("status") != "Succeeded":
            continue
        data = call(f"{base}/exports/{job['id']}/file", raw=True)
        if fmt == "PNG":
            out.write_bytes(data)
        else:
            import fitz
            pdf = out.with_suffix(".pdf")
            pdf.write_bytes(data)
            fitz.open(pdf)[0].get_pixmap(dpi=144).save(str(out))
        print("saved", out)
        return out
    raise SystemExit("export failed")


def side_by_side(a, b, out):
    from PIL import Image
    A, B = Image.open(a).convert("RGB"), Image.open(b).convert("RGB")
    h = max(A.height, B.height)
    im = Image.new("RGB", (A.width + B.width + 20, h), (255, 255, 255))
    im.paste(A, (0, 0)); im.paste(B, (A.width + 20, 0))
    im.save(out)
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--workspace", required=True); ap.add_argument("--report", required=True); ap.add_argument("--page", required=True)
    ap.add_argument("--out", required=True); ap.add_argument("--filter"); ap.add_argument("--compare")
    a = ap.parse_args(argv)
    out = export_page(a.workspace, a.report, a.page, a.out, a.filter)
    if a.compare:
        print("side by side:", side_by_side(out, a.compare, Path(out).with_name(Path(out).stem + "_vs_other.png")))


if __name__ == "__main__":
    main()
