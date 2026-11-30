#!/usr/bin/env python3
"""Download historical Citi Bike station status (inventory and capacity) from Kaggle.

Source: https://www.kaggle.com/datasets/rosenthal/citi-bike-stations
Collected by Ethan Rosenthal, licensed CC BY 4.0. No account is needed.

Defaults to 2016-2020, the years that overlap the downloaded trip data
(the archive starts in September 2016). Re-running skips finished files and
resumes partial ones.

    python3 download_station_status.py
    python3 download_station_status.py --from 2024 --to 2026
"""

import argparse
import json
import re
import subprocess
import sys
import urllib.request
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

API = "https://www.kaggle.com/api/v1/datasets"
DATASET = "rosenthal/citi-bike-stations"
FILE_NAME = re.compile(r"citi_bike_stations_(20\d{2})\.parquet")


def list_files():
    """Return [(name, size_in_bytes, year)] for the yearly Parquet files."""
    with urllib.request.urlopen(f"{API}/list/{DATASET}", timeout=60) as response:
        listing = json.load(response)
    files = []
    for item in listing["datasetFiles"]:
        match = FILE_NAME.fullmatch(item["name"])
        if match:
            files.append((item["name"], int(item["totalBytes"]), int(match[1])))
    return sorted(files)


def download(name, size, out_dir):
    target = out_dir / name
    if target.exists() and target.stat().st_size == size:
        return "already downloaded"

    part = out_dir / (name + ".part")
    if part.exists() and part.stat().st_size > size:
        part.unlink()
    if not part.exists() or part.stat().st_size < size:
        subprocess.run(
            [
                "curl",
                "--fail",
                "--silent",
                "--show-error",
                "--location",
                "--retry",
                "10",
                "--retry-all-errors",
                "--retry-delay",
                "5",
                "--continue-at",
                "-",
                "--output",
                str(part),
                f"{API}/download/{DATASET}/{name}",
            ],
            check=True,
        )
    got = part.stat().st_size
    if got != size:
        raise RuntimeError(f"size mismatch: got {got}, expected {size}")
    with part.open("rb") as stream:
        head = stream.read(4)
        stream.seek(-4, 2)
        tail = stream.read(4)
    if head != b"PAR1" or tail != b"PAR1":
        raise RuntimeError("not a complete Parquet file")
    part.replace(target)
    return "downloaded"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument("--from", dest="first", type=int, default=2016, help="first year")
    parser.add_argument("--to", dest="last", type=int, default=2020, help="last year")
    parser.add_argument(
        "--out",
        type=Path,
        default=Path(__file__).resolve().parent / "data" / "raw" / "station_status",
    )
    args = parser.parse_args()

    files = [f for f in list_files() if args.first <= f[2] <= args.last]
    if not files:
        print("No files match those years.")
        return 1
    total = sum(size for _, size, _ in files)
    print(f"{len(files)} files, {total / 1e9:.2f} GB", flush=True)

    args.out.mkdir(parents=True, exist_ok=True)
    failed = []
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = {pool.submit(download, name, size, args.out): name for name, size, _ in files}
        for job in as_completed(jobs):
            name = jobs[job]
            try:
                print(f"{name}: {job.result()}", flush=True)
            except Exception as error:
                failed.append(name)
                print(f"FAILED {name}: {error}", flush=True)

    if failed:
        print(f"{len(failed)} file(s) failed. Run the script again to resume.")
        return 1
    print(f"All files are in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
