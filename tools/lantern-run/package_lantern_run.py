"""Add Lantern Run to the official SuperTux 0.7.0.1 Windows x64 portable ZIP.

Usage: python package_lantern_run.py UPSTREAM.zip data/levels/lantern-run OUTPUT.zip
"""

import argparse
import hashlib
from pathlib import Path
from tempfile import TemporaryDirectory
from zipfile import ZIP_STORED, ZipFile, ZipInfo


UPSTREAM_SHA256 = "0c13027f052d8978715c81bb131c33364309eec94179a408388c5bf4ed995fc9"
ZIP_ROOT = "SuperTux-portable/"
LEVEL_ROOT = ZIP_ROOT + "data/levels/lantern-run/"
GUIDE = "Lantern-Run-zh-CN.txt"


def package(upstream, levelset, output):
    if upstream.resolve() == output.resolve() or output.resolve().is_relative_to(levelset.resolve()):
        raise ValueError("Choose an output ZIP separate from both inputs")
    if not (levelset / "info").is_file() or not any(levelset.glob("*.stl")):
        raise ValueError("Expected a SuperTux level directory containing info and .stl files")

    extra = [(ZIP_ROOT + GUIDE, Path(__file__).with_name(GUIDE))]
    for path in sorted(levelset.rglob("*")):
        if path.is_file():
            extra.append((LEVEL_ROOT + path.relative_to(levelset).as_posix(), path))

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent) as tmp:
        candidate = Path(tmp) / "release.zip"
        sha256 = hashlib.sha256()
        with upstream.open("rb") as source, candidate.open("wb") as copy:
            while chunk := source.read(1024 * 1024):
                sha256.update(chunk)
                copy.write(chunk)
        if sha256.hexdigest() != UPSTREAM_SHA256:
            raise ValueError("Expected the official SuperTux-v0.7.0.1-win64-portable.zip (SHA-256 mismatch)")

        # Appending reuses the original compressed bytes, including all licenses and credits.
        with ZipFile(candidate, "a") as archive:
            names = {name.casefold() for name in archive.namelist()}
            for name, path in extra:
                if name.casefold() in names:
                    raise ValueError(f"Duplicate Windows archive name: {name}")
                names.add(name.casefold())
                # Fixed metadata and stored text make the result independent of checkout times and zlib.
                entry = ZipInfo(name)
                entry.create_system = 3
                entry.external_attr = 0o100644 << 16
                archive.writestr(entry, path.read_bytes(), compress_type=ZIP_STORED)
        candidate.replace(output)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("upstream", type=Path)
    parser.add_argument("levelset", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    try:
        package(args.upstream, args.levelset, args.output)
    except (OSError, ValueError) as error:
        parser.exit(1, f"Packaging failed: {error}\n")
