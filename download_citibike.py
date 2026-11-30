#!/usr/bin/env python3
"""Download Citi Bike trip data from the public S3 bucket.

The file list comes from the S3 ListObjectsV2 API (no key or account needed).
Re-running is safe: finished files are skipped and partial ones are resumed.

    python3 download_citibike.py                  # NYC files plus requested JC files
    python3 download_citibike.py --list           # show files, download nothing
    python3 download_citibike.py --from 2024      # 2024 onwards
    python3 download_citibike.py --from 2019 --to 2021
    python3 download_citibike.py --only FILE.zip FILE2.zip
"""

import argparse
import re
import subprocess
import sys
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

BUCKET = "https://s3.amazonaws.com/tripdata"
NS = "{http://s3.amazonaws.com/doc/2006-03-01/}"
# The owner explicitly requested these five Jersey City files in addition to
# the NYC archives. Keep the default scope limited to that list.
JERSEY_CITY_FILES = {
    "JC-201509-citibike-tripdata.csv.zip",
    "JC-201510-citibike-tripdata.csv.zip",
    "JC-201511-citibike-tripdata.csv.zip",
    "JC-201512-citibike-tripdata.csv.zip",
    "JC-201601-citibike-tripdata.csv.zip",
}
NYC_FILE = re.compile(r"(20\d{2})(\d{2})?-citibike-tripdata(\.csv)?\.zip")


def list_files():
    """Return requested NYC and Jersey City archives as (name, size, year)."""
    files, token = [], None
    while True:
        query = {"list-type": "2"}
        if token:
            query["continuation-token"] = token
        url = f"{BUCKET}?{urllib.parse.urlencode(query)}"
        with urllib.request.urlopen(url, timeout=60) as response:
            root = ET.fromstring(response.read())
        for item in root.findall(NS + "Contents"):
            name = item.findtext(NS + "Key")
            match = NYC_FILE.fullmatch(name)
            if match or name in JERSEY_CITY_FILES:
                year = int(match[1]) if match else int(name[3:7])
                files.append((name, int(item.findtext(NS + "Size")), year))
        if root.findtext(NS + "IsTruncated") != "true":
            return sorted(files)
        token = root.findtext(NS + "NextContinuationToken")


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
                f"{BUCKET}/{name}",
            ],
            check=True,
        )
    got = part.stat().st_size
    if got != size:
        raise RuntimeError(f"size mismatch: got {got}, expected {size}")
    part.replace(target)
    return "downloaded"


def main():
    parser = argparse.ArgumentParser(
        description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter
    )
    parser.add_argument(
        "--from", dest="first", type=int, default=2013, help="first year"
    )
    parser.add_argument("--to", dest="last", type=int, default=9999, help="last year")
    parser.add_argument(
        "--out", type=Path, default=Path(__file__).resolve().parent / "data" / "raw"
    )
    parser.add_argument("--jobs", type=int, default=4, help="parallel downloads")
    parser.add_argument("--list", action="store_true", help="list files and exit")
    parser.add_argument(
        "--only",
        nargs="+",
        metavar="FILENAME",
        help="download only these exact archive names",
    )
    args = parser.parse_args()

    files = [f for f in list_files() if args.first <= f[2] <= args.last]
    if args.only:
        available = {name for name, _, _ in files}
        unknown = set(args.only) - available
        if unknown:
            parser.error(
                f"archive names are not in the selected listing: {sorted(unknown)}"
            )
        selected = set(args.only)
        files = [f for f in files if f[0] in selected]
    total = sum(size for _, size, _ in files)
    print(f"{len(files)} files, {total / 1e9:.2f} GB", flush=True)
    if args.list:
        for name, size, _ in files:
            print(f"{size / 1e6:10.1f} MB  {name}")
        return 0

    args.out.mkdir(parents=True, exist_ok=True)
    failed, done = [], 0
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        jobs = {pool.submit(download, n, s, args.out): (n, s) for n, s, _ in files}
        for job in as_completed(jobs):
            name, size = jobs[job]
            try:
                status = job.result()
                done += size
                print(f"[{done / total:6.1%}] {name}: {status}", flush=True)
            except (OSError, subprocess.CalledProcessError, RuntimeError) as error:
                failed.append(name)
                print(f"FAILED {name}: {error}", flush=True)

    if failed:
        print(f"{len(failed)} file(s) failed. Run the script again to resume.")
        return 1
    print(f"All files are in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
