"""Install the checksum-pinned local Java runtime without changing system Java."""

import hashlib
import json
import tarfile
import urllib.request
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[2]
    config = json.loads((root / "spark-runtime.json").read_text())
    target = root / "data/tools"
    target.mkdir(parents=True, exist_ok=True)
    archive = target / "temurin21-jre.tar.gz"
    if not archive.exists():
        partial = archive.with_suffix(".gz.part")
        urllib.request.urlretrieve(config["url"], partial)
        partial.replace(archive)
    if hashlib.sha256(archive.read_bytes()).hexdigest() != config["sha256"]:
        raise ValueError("Java archive checksum differs from spark-runtime.json")
    with tarfile.open(archive) as stream:
        stream.extractall(target, filter="data")
    print("Pinned Java installed under data/tools; Spark discovers it automatically.")


if __name__ == "__main__":
    main()
