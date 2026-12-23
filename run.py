"""CloudPulse launcher.  python run.py --demo   |   python run.py"""
import argparse
import os
from pathlib import Path

from app import edition


def main():
    parser = argparse.ArgumentParser(description=f"CloudPulse {edition.TITLE}")
    parser.add_argument("--demo", action="store_true", help="fictional data in a separate workspace")
    parser.add_argument("--port", type=int, default=edition.PORT)
    parser.add_argument("--import-file", type=Path, nargs="+", help="import bills without starting the server")
    parser.add_argument("--replace", action="store_true")
    parser.add_argument("--month", help="YYYY-MM for files without dates")
    args = parser.parse_args()
    os.environ["CLOUDPULSE_DEMO"] = "1" if args.demo else "0"
    from app.billing import ingest, records, workspace
    if args.import_file:
        if args.demo:
            parser.error("Use --import-file without --demo.")
        for path in args.import_file:
            print(ingest(path.read_bytes(), path.name, args.replace, args.month))
        return
    if not Path("frontend/dist/index.html").exists():
        parser.error("Build the frontend first: npm --prefix frontend run build")
    if args.demo:
        from app.demo import load, write_samples
        if not next(records(), None):
            load()
        write_samples(workspace() / "samples")
    import uvicorn
    print(f"Open http://127.0.0.1:{args.port}/")
    uvicorn.run("backend.main:app", host="127.0.0.1", port=args.port)


if __name__ == "__main__":
    main()
