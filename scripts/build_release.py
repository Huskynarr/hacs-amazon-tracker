"""Build the Marketplace ZIP from tracked runtime files."""

import argparse
import json
from pathlib import Path
import subprocess
from zipfile import ZIP_DEFLATED, ZipFile

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = Path("custom_components/amazon_tracker")
RUNTIME_SUFFIXES = {".js", ".json", ".png", ".py", ".svg", ".yaml"}


def build_release(output: Path) -> None:
    """Archive the contents of the integration at the root of the ZIP."""
    config = json.loads((ROOT / "hacs.json").read_text())
    if not config.get("zip_release") or config.get("filename") != "amazon_tracker.zip":
        raise SystemExit("hacs.json must select amazon_tracker.zip")
    tracked = subprocess.check_output(["git", "ls-files", "-z", "--", str(COMPONENT)], cwd=ROOT)
    files = sorted(Path(name.decode()) for name in tracked.split(b"\0") if name)
    names = {path.relative_to(COMPONENT).as_posix() for path in files if path.suffix in RUNTIME_SUFFIXES}
    required = {
        "__init__.py",
        "manifest.json",
        "services.yaml",
        "brand/icon.png",
        "static/amazon-tracker-card.js",
        "static/pending-packages-card.js",
        "translations/en.json",
    }
    if missing := required - names:
        raise SystemExit(f"Missing files: {', '.join(sorted(missing))}")
    output.mkdir(parents=True, exist_ok=True)
    artifact = output / config["filename"]
    with ZipFile(artifact, "w", compression=ZIP_DEFLATED) as archive:
        for name in sorted(names):
            archive.write(ROOT / COMPONENT / name, name)
    with ZipFile(artifact) as archive:
        if archive.testzip() is not None:
            raise SystemExit(f"Corrupt ZIP: {artifact}")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    build_release(parser.parse_args().output)
