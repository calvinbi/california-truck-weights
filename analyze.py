"""Build analysis outputs and the standalone portfolio page."""
import argparse
import base64
import io
import json
import zipfile
import os
from pathlib import Path
from tempfile import NamedTemporaryFile

from src.forecast import backtest, read_availability, read_port
from src.wim import STATIONS, highlight, read_wim

ROOT = Path(__file__).resolve().parent


def write_file(path, text):
    path.parent.mkdir(parents=True, exist_ok=True)
    with NamedTemporaryFile("w", dir=path.parent, delete=False, encoding="utf-8") as f:
        f.write(text)
    os.replace(f.name, path)


def download_url(content, mime):
    return "data:" + mime + ";base64," + base64.b64encode(content).decode()


def source_bundle(port_path):
    """Only public research files. Never package raw station observations."""
    files = ["README.md", "DATA_REQUEST.md", "requirements.txt", "analyze.py",
             "data/benchmark-notes.md", "src/wim.py", "src/forecast.py", "tests/test_analysis.py",
             "site/page.html", "site/chart.js", "site/scene.js", "site/style.css",
             "site/assets/Barlow-OFL.txt", "site/assets/barlow-condensed.woff",
             "site/assets/truck.glb", "site/assets/crossing.webp", "site/assets/crossing.json",
             "site/assets/crossing-poster.webp", "site/render_crossing.py"]
    stream = io.BytesIO()
    with zipfile.ZipFile(stream, "w") as archive:
        for name in files + ["data/oakland.csv"]:
            content = port_path.read_bytes() if name == "data/oakland.csv" else (ROOT / name).read_bytes()
            info = zipfile.ZipInfo(name)
            archive.writestr(info, content, compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--wim", nargs="+", type=Path, help="Disjoint CSVs or CSV.gz files")
    p.add_argument("--station", choices=STATIONS, default="1")
    p.add_argument("--unit", choices=["lb", "kg"])
    p.add_argument("--mapping", type=Path, help="JSON object from original column names to canonical names")
    p.add_argument("--lanes", nargs="+", help="Metadata-confirmed direction:lane values, e.g. N:1 S:1")
    p.add_argument("--availability", type=Path, help="Dated evidence of availability for the as-issued weekly records")
    p.add_argument("--port", type=Path, default=ROOT / "data/oakland.csv")
    p.add_argument("--holdout-start", default="2025-01")
    p.add_argument("--output", type=Path, default=ROOT / "dist")
    args = p.parse_args()
    port = read_port(args.port)
    weeks, audit = [], {}
    if args.wim:
        mapping = json.loads(args.mapping.read_text()) if args.mapping else {}
        weeks, audit = read_wim(args.wim, args.station, args.unit, mapping, set(args.lanes or []))
    test = backtest(weeks, port, read_availability(args.availability), bool(args.lanes), args.holdout_start)
    result = dict(station=STATIONS[args.station], station_id=args.station, port=port, forecast=test,
                  week_note=highlight(weeks), audit=audit, lanes_confirmed=bool(args.lanes),
                  weeks=[{k: v for k, v in w.items() if k != "groups"} for w in weeks])
    payload = json.dumps(result, allow_nan=False, ensure_ascii=False, indent=2)
    html = (ROOT / "site/page.html").read_text()
    assets = ROOT / "site/assets"
    film = json.loads((assets / "crossing.json").read_text())
    film["image"] = download_url((assets / "crossing.webp").read_bytes(), "image/webp")
    model_zip = io.BytesIO()
    with zipfile.ZipFile(model_zip, "w") as archive:
        archive.writestr(zipfile.ZipInfo("i5-weigh-station.glb"), (assets / "truck.glb").read_bytes(),
                         compress_type=zipfile.ZIP_DEFLATED)
    css = (ROOT / "site/style.css").read_text().replace(
        "@@FONT@@", download_url((assets / "barlow-condensed.woff").read_bytes(), "font/woff"))
    for key, val in {
        "@@PORT_FILE@@": download_url(args.port.read_bytes(), "text/csv"),
        "@@REQUEST_FILE@@": download_url((ROOT / "DATA_REQUEST.md").read_bytes(), "text/plain"),
        "@@METHOD_FILE@@": download_url((ROOT / "README.md").read_bytes(), "text/plain"),
        "@@SOURCE_ZIP@@": download_url(source_bundle(args.port), "application/zip"),
        "@@STYLE@@": css,
        "@@SCRIPT@@": (ROOT / "site/chart.js").read_text(),
        "@@SCENE_JS@@": (ROOT / "site/scene.js").read_text(),
        "@@POSTER@@": download_url((assets / "crossing-poster.webp").read_bytes(), "image/webp"),
        "@@FRAMES@@": json.dumps(film, separators=(",", ":")),
        "@@MODEL_FILE@@": download_url(model_zip.getvalue(), "application/zip"),
        "@@DATA@@": payload.replace("<", r"\u003c"),
    }.items():
        html = html.replace(key, val)
    write_file(args.output / "analysis.json", payload + "\n")
    write_file(args.output / "index.html", html)
    print(f"{len(port)} dated port readings | {len(weeks)} calendar weeks | {len(test['predictions'])} held-out predictions")
    print(test["note"])


if __name__ == "__main__":
    main()
