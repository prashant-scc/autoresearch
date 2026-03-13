"""
evaluate.py — Fixed evaluation infrastructure for compression research.

This file is READ-ONLY. Do not modify it.

It provides:
  - Silesia corpus download and caching (~207 MB, standard compression benchmark)
  - get_test_files(): list of corpus file paths
  - evaluate_compression_ratio(compressor_fn): the ground-truth metric
  - TIME_BUDGET: fixed 5-minute wall-clock budget

Run this file directly once to download and verify the corpus:
    uv run evaluate.py
"""

import io
import time
import zipfile
import urllib.request
from pathlib import Path
from typing import Callable

# Fixed constants — do not change
TIME_BUDGET = 300  # 5-minute wall-clock limit (matches original autoresearch)
CACHE_DIR = Path("~/.cache/compression_bench/silesia").expanduser()

# Silesia corpus — 12 diverse files, ~207 MB uncompressed
# https://sun.aei.polsl.pl/~sdeor/corpus/
SILESIA_URLS = [
    "http://sun.aei.polsl.pl/~sdeor/corpus/silesia.zip",
    "https://github.com/MiloszKrajewski/SilesiaCorpus/releases/download/1.0/silesia.zip",
]

SILESIA_FILES = [
    "dickens",   # English text (Charles Dickens) ~6.4 MB
    "mozilla",   # Mozilla tarball (binary)       ~51.2 MB
    "mr",        # Medical records (binary)        ~9.9 MB
    "nci",       # Chemical database (text)        ~33.2 MB
    "ooffice",   # OpenOffice.org DLL (binary)     ~6.1 MB
    "osdb",      # MySQL database (binary)         ~10.1 MB
    "reymont",   # PDF file                        ~6.6 MB
    "samba",     # Samba source (text)             ~21.7 MB
    "sao",       # Star catalog                    ~7.0 MB
    "webster",   # English dictionary (text)       ~41.0 MB
    "xml",       # XML files                       ~5.2 MB
    "x-ray",     # X-ray medical image             ~8.5 MB
]


def _find_in_zip(zf: zipfile.ZipFile, name: str) -> str | None:
    """Find a zip entry matching a corpus filename (handles subdirectories)."""
    for entry in zf.namelist():
        if entry.rstrip("/").split("/")[-1] == name:
            return entry
    return None


def download_silesia() -> Path:
    """Download and cache the Silesia corpus. Returns the cache directory."""
    CACHE_DIR.mkdir(parents=True, exist_ok=True)

    # Check if all files already present
    if all((CACHE_DIR / f).exists() for f in SILESIA_FILES):
        return CACHE_DIR

    missing = [f for f in SILESIA_FILES if not (CACHE_DIR / f).exists()]
    print(f"Downloading Silesia corpus ({len(missing)} files missing)...")

    zip_path = CACHE_DIR / "silesia.zip"
    downloaded = False
    for url in SILESIA_URLS:
        try:
            print(f"  Trying {url} ...")
            urllib.request.urlretrieve(url, zip_path)
            downloaded = True
            break
        except Exception as e:
            print(f"  Failed: {e}")

    if not downloaded:
        raise RuntimeError(
            "Could not download Silesia corpus from any mirror.\n"
            "Please download manually:\n"
            f"  wget -P {CACHE_DIR} http://sun.aei.polsl.pl/~sdeor/corpus/silesia.zip\n"
            f"  unzip {CACHE_DIR}/silesia.zip -d {CACHE_DIR}"
        )

    print("Extracting...")
    with zipfile.ZipFile(zip_path, "r") as zf:
        for name in SILESIA_FILES:
            if (CACHE_DIR / name).exists():
                continue
            entry = _find_in_zip(zf, name)
            if entry is None:
                print(f"  WARNING: '{name}' not found in zip, skipping")
                continue
            data = zf.read(entry)
            (CACHE_DIR / name).write_bytes(data)
            print(f"  {name}: {len(data) / 1024:.0f} KB")

    zip_path.unlink()
    print(f"Silesia corpus ready at {CACHE_DIR}")
    return CACHE_DIR


def get_test_files() -> list[Path]:
    """Return paths to all available Silesia corpus files."""
    corpus_dir = download_silesia()
    files = [corpus_dir / f for f in SILESIA_FILES if (corpus_dir / f).exists()]
    if not files:
        raise RuntimeError(f"No Silesia files found in {corpus_dir}")
    return files


def evaluate_compression_ratio(compressor_fn: Callable[[bytes], bytes]) -> float:
    """
    Evaluate compression ratio on the full Silesia corpus. Lower is better.

    compression_ratio = total_compressed_bytes / total_original_bytes

    A ratio of 1.0 means no compression at all.
    zstd default (level 3) achieves ~0.31 on Silesia.

    Args:
        compressor_fn: callable that takes raw bytes and returns compressed bytes.

    Returns:
        Compression ratio as a float (lower is better).
    """
    files = get_test_files()
    total_original = 0
    total_compressed = 0

    for path in files:
        data = path.read_bytes()
        compressed = compressor_fn(data)
        total_original += len(data)
        total_compressed += len(compressed)

    return total_compressed / total_original


if __name__ == "__main__":
    # One-time setup: download the Silesia corpus and print a summary.
    print("Setting up Silesia compression benchmark...")
    files = get_test_files()
    total_mb = sum(f.stat().st_size for f in files) / 1024 / 1024
    print(f"\nReady: {len(files)} files, {total_mb:.1f} MB total")
    print()
    for f in files:
        print(f"  {f.name:<12} {f.stat().st_size / 1024 / 1024:.1f} MB")
    print()
    print("Run 'uv run compress.py' to evaluate compression.")
