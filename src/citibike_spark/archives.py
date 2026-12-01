"""Extract every trip CSV, including nested archives, without duplicate copies."""

import csv
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path, PurePosixPath

from .runtime import OUTPUT, ROOT, save_json

EXTRACT_VERSION = 2


def extract_archive(path, destination=None):
    """Retain unique CSV basenames; conflicting copies fail instead of guessing.

    Identical basename/size/CRC copies inside one source archive are packaging
    duplicates. Distinct months/parts are retained. ZIP reads verify CRC on EOF.
    Paths are flattened, never trusted as extraction destinations.
    """
    path = Path(path)
    destination = Path(destination or OUTPUT / "trip_csv" / path.stem)
    manifest = destination / "manifest.json"
    identity = {"bytes": path.stat().st_size, "mtime_ns": path.stat().st_mtime_ns}
    previous = {}
    if manifest.exists():
        cached = json.loads(manifest.read_text())
        if cached["identity"] == identity:
            previous = {item["member"]: item for item in cached["files"]}
        if (
            cached["identity"] == identity
            and cached["version"] == 1
            and all(
                Path(x["path"]).exists() and Path(x["path"]).stat().st_size == x["bytes"]
                for x in cached["files"]
            )
        ):
            # Version 1 already CRC-verified extraction. Version 2 changes only
            # which repackaged month variant is selected, not the CSV bytes.
            folder_months = {
                (
                    x["member"].rsplit("!", 1)[0] if "!" in x["member"] else "",
                    PurePosixPath(x["member"].rsplit("!", 1)[-1]).name[:6],
                )
                for x in cached["files"]
                if len(PurePosixPath(x["member"].rsplit("!", 1)[-1]).parts) >= 3
            }
            selected = []
            for x in cached["files"]:
                parent, _, leaf = x["member"].rpartition("!")
                parts = PurePosixPath(leaf).parts
                if len(parts) < 3 and (parent, parts[-1][:6]) in folder_months:
                    cached["packaging_duplicates_skipped"].append(
                        x["member"] + " [alternate flat monthly variant]"
                    )
                else:
                    selected.append(x)
            cached["files"] = selected
            cached["version"] = EXTRACT_VERSION
            save_json(manifest, cached)
            return cached
        if (
            cached["identity"] == identity
            and cached["version"] == EXTRACT_VERSION
            and all(
                Path(x["path"]).exists() and Path(x["path"]).stat().st_size == x["bytes"]
                for x in cached["files"]
            )
        ):
            return cached
    destination.mkdir(parents=True, exist_ok=True)
    seen, files, duplicates = {}, [], []

    def visit(archive, prefix=""):
        # Annual repackages sometimes include the same month both as an older
        # flat CSV and in split month folders. Prefer the month-folder variant,
        # as in the previous exploration, and record excluded alternatives.
        folder_months = {
            PurePosixPath(i.filename).name[:6]
            for i in archive.infolist()
            if len(PurePosixPath(i.filename).parts) >= 3
            and re.match(r"20\d{4}", PurePosixPath(i.filename).name)
            and i.filename.endswith(".csv")
            and "__MACOSX" not in i.filename
        }
        for info in sorted(archive.infolist(), key=lambda i: i.filename):
            parts = PurePosixPath(info.filename).parts
            if info.is_dir() or "__MACOSX" in parts or any(p.startswith(".") for p in parts):
                continue
            origin = prefix + info.filename
            if info.filename.lower().endswith(".zip"):
                with tempfile.TemporaryFile(dir=destination) as spool:
                    with archive.open(info) as source:
                        shutil.copyfileobj(source, spool, 8 * 1024 * 1024)
                    spool.seek(0)
                    with zipfile.ZipFile(spool) as inner:
                        visit(inner, origin + "!")
            elif info.filename.lower().endswith(".csv"):
                name = parts[-1]
                if len(parts) < 3 and name[:6] in folder_months:
                    duplicates.append(origin + " [alternate flat monthly variant]")
                    continue
                signature = (info.file_size, info.CRC)
                if name in seen:
                    if seen[name] != signature:
                        raise ValueError(f"Conflicting CSV copies: {path.name}: {origin}")
                    duplicates.append(origin)
                    continue
                seen[name] = signature
                target = destination / name
                prior = previous.get(origin, {})
                reused = (
                    prior.get("crc32") == info.CRC
                    and target.exists()
                    and target.stat().st_size == info.file_size
                )
                if not reused:
                    temporary = target.with_suffix(".csv.part")
                    with archive.open(info) as source, temporary.open("wb") as output:
                        shutil.copyfileobj(source, output, 8 * 1024 * 1024)
                    temporary.replace(target)
                with target.open(encoding="utf-8-sig", newline="") as stream:
                    header = next(csv.reader(stream))
                files.append(
                    {
                        "path": str(target.resolve()),
                        "member": origin,
                        "bytes": info.file_size,
                        "crc32": info.CRC,
                        "header": header,
                    }
                )

    with zipfile.ZipFile(path) as archive:
        visit(archive)
    if not files:
        raise ValueError(f"No trip CSV files in {path}")
    result = {
        "archive": str(path.relative_to(ROOT)) if path.is_relative_to(ROOT) else str(path),
        "identity": identity,
        "version": EXTRACT_VERSION,
        "files": files,
        "packaging_duplicates_skipped": duplicates,
    }
    save_json(manifest, result)
    return result
