"""Leakage-safe, bounded-memory loader for the public PSB2 synthesis suite.

This adapter intentionally does not import psb2-python: its fetch_examples()
uses the process-global random generator and independently samples train/test
from the same random pool, so overlap is possible. Here a single reservoir
sample creates disjoint train and test pools with a local seeded RNG.
"""
from __future__ import annotations

import hashlib
import json
import os
import random
import sqlite3
import tempfile
import urllib.error
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Iterable

PSB2_PROBLEMS = (
    "basement", "bouncing-balls", "bowling", "camel-case", "coin-sums",
    "cut-vector", "dice-game", "find-pair", "fizz-buzz", "fuel-cost",
    "gcd", "indices-of-substring", "leaders", "luhn", "mastermind",
    "middle-character", "paired-digits", "shopping-list", "snow-day",
    "solve-boolean", "spin-words", "square-digits", "substitution-cipher",
    "twitter", "vector-distance",
)
# The public Zenodo record for dataset version 1.0.1 explicitly displays
# "MIT License" under Rights -> License. This dataset license is separate from
# the EPL-2.0 license of the optional psb2-python helper, which is not imported.
PSB2_DATASET_VERSION = "1.0.1"
PSB2_DATASET_LICENSE = "MIT"
PSB2_DATASET_DOI = "10.5281/zenodo.5084812"
PSB2_DATASET_RECORD_URL = "https://zenodo.org/records/5084812"
PSB2_DATASET_LICENSE_SOURCE = PSB2_DATASET_RECORD_URL
_BASE_URL = "https://psb2-datasets.s3.amazonaws.com/PSB2/datasets"


@dataclass(frozen=True)
class PSB2Split:
    problem: str
    train: tuple[dict[str, Any], ...]
    test: tuple[dict[str, Any], ...]
    edge_count: int
    random_count: int
    edge_sha256: str
    random_sha256: str
    seed: int
    edge_random_overlap_excluded_count: int
    random_duplicate_rows_excluded_count: int
    dataset_version: str = PSB2_DATASET_VERSION
    dataset_license: str = PSB2_DATASET_LICENSE
    dataset_doi: str = PSB2_DATASET_DOI
    dataset_record_url: str = PSB2_DATASET_RECORD_URL


def _sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def _download(url: str, destination: Path, timeout: float = 60.0) -> None:
    """Download atomically; never leave a partial file looking like a cache hit."""
    destination.parent.mkdir(parents=True, exist_ok=True)
    fd, temporary_name = tempfile.mkstemp(
        prefix=destination.name + ".", suffix=".part", dir=destination.parent
    )
    os.close(fd)
    temporary = Path(temporary_name)
    try:
        request = urllib.request.Request(url, headers={"User-Agent": "wisdom-ai-nra-research/1.0"})
        with urllib.request.urlopen(request, timeout=timeout) as response, temporary.open("wb") as output:
            status = getattr(response, "status", 200)
            if status != 200:
                raise OSError(f"unexpected HTTP status {status} for {url}")
            while chunk := response.read(1024 * 1024):
                output.write(chunk)
        if temporary.stat().st_size == 0:
            raise OSError(f"empty dataset download: {url}")
        temporary.replace(destination)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def psb2_source_url(problem: str, kind: str) -> str:
    """Return the pinned public source URL for one PSB2 JSONL file."""
    if problem not in PSB2_PROBLEMS:
        raise ValueError(f"unknown PSB2 problem: {problem!r}")
    if kind not in {"edge", "random"}:
        raise ValueError("PSB2 source kind must be 'edge' or 'random'")
    return f"{_BASE_URL}/{problem}/{problem}-{kind}.json"


def _ensure_dataset(cache_dir: Path, problem: str, kind: str) -> Path:
    path = cache_dir / "datasets" / problem / f"{problem}-{kind}.json"
    if not path.is_file() or path.stat().st_size == 0:
        _download(psb2_source_url(problem, kind), path)
    return path


def _read_jsonl(path: Path) -> Iterable[dict[str, Any]]:
    with path.open("r", encoding="utf-8") as stream:
        for line_number, line in enumerate(stream, 1):
            if not line.strip():
                continue
            try:
                row = json.loads(line)
            except json.JSONDecodeError as exc:
                raise ValueError(f"invalid JSONL at {path}:{line_number}") from exc
            if not isinstance(row, dict):
                raise ValueError(f"expected JSON object at {path}:{line_number}")
            yield row


def _canonical_row_key(row: dict[str, Any]) -> str:
    return json.dumps(row, sort_keys=True, separators=(",", ":"), ensure_ascii=False)


def _exclude_edge_duplicates(
    stream: Iterable[dict[str, Any]],
    edge_rows: Iterable[dict[str, Any]],
    excluded_counter: list[int],
    duplicate_counter: list[int],
    seen_database: Path,
) -> Iterable[dict[str, Any]]:
    """Exclude edge duplicates and repeated random rows before splitting.

    Deduplication is by canonical JSON content, not source-line identity, so
    identical examples cannot leak across train and test. The million-row
    random pool is indexed in a temporary SQLite database rather than a
    process-wide Python set, keeping RAM bounded by the edge set and reservoir.
    """
    edge_keys = {_canonical_row_key(row) for row in edge_rows}
    connection = sqlite3.connect(str(seen_database))
    try:
        connection.execute("PRAGMA journal_mode=OFF")
        connection.execute("PRAGMA synchronous=OFF")
        connection.execute(
            "CREATE TABLE seen_random (row_key TEXT PRIMARY KEY) WITHOUT ROWID"
        )
        for row in stream:
            key = _canonical_row_key(row)
            if key in edge_keys:
                excluded_counter[0] += 1
                continue
            cursor = connection.execute(
                "INSERT OR IGNORE INTO seen_random(row_key) VALUES (?)", (key,)
            )
            if cursor.rowcount == 0:
                duplicate_counter[0] += 1
                continue
            yield row
        connection.commit()
    finally:
        connection.close()


def _reservoir_sample(stream: Iterable[dict[str, Any]], size: int,
                      rng: random.Random) -> tuple[list[dict[str, Any]], int]:
    """Uniform reservoir sample using O(size) memory."""
    if type(size) is not int or size < 0:
        raise ValueError("reservoir size must be a non-negative integer")
    if not isinstance(rng, random.Random):
        raise TypeError("rng must be an instance of random.Random")
    reservoir: list[dict[str, Any]] = []
    count = 0
    for count, item in enumerate(stream, 1):
        if len(reservoir) < size:
            reservoir.append(item)
        elif size:
            index = rng.randrange(count)
            if index < size:
                reservoir[index] = item
    return reservoir, count


def load_psb2_split(
    problem: str,
    cache_dir: str | Path,
    *,
    n_train: int = 200,
    n_test: int = 2000,
    seed: int = 0,
    allow_unverified_dataset: bool = False,
) -> PSB2Split:
    """Load one PSB2 task with edge cases in train and disjoint random samples.

    All edge examples are required in training, following the PSB2 authors'
    recommended protocol. If n_train is smaller than the edge set, fail
    instead of silently sampling away edge cases. Remaining training examples
    and test examples are sampled without replacement from the random pool
    using one local RNG. The random pool is streamed once; memory use is
    O(n_train+n_test), not O(dataset size).

    The public Zenodo record for dataset version 1.0.1 explicitly lists
    MIT under Rights -> License. The optional psb2-python sampling library has
    a separate EPL-2.0 code license; this adapter does not import that library.
    Raw data-file hashes are recorded to identify the downloaded snapshot.
    The explicit allow_unverified_dataset override exists only for local
    synthetic adapter tests; research runs must leave it false.
    """
    if not isinstance(allow_unverified_dataset, bool):
        raise TypeError("allow_unverified_dataset must be a boolean")
    if PSB2_DATASET_LICENSE == "UNVERIFIED" and not allow_unverified_dataset:
        raise PermissionError(
            "PSB2 dataset reuse is blocked because its dataset license is unverified; "
            "confirm the dataset rights and update the recorded license before use"
        )
    if problem not in PSB2_PROBLEMS:
        raise ValueError(f"unknown PSB2 problem: {problem!r}")
    if type(n_train) is not int or type(n_test) is not int or type(seed) is not int:
        raise TypeError("n_train, n_test, and seed must be integers")
    if n_train < 1 or n_test < 1 or seed < 0:
        raise ValueError("n_train and n_test must be positive; seed must be non-negative")

    cache = Path(cache_dir)
    edge_path = _ensure_dataset(cache, problem, "edge")
    random_path = _ensure_dataset(cache, problem, "random")
    edge_rows = list(_read_jsonl(edge_path))
    rng = random.Random(seed)

    if len(edge_rows) > n_train:
        raise ValueError(
            f"n_train={n_train} is smaller than the {len(edge_rows)} PSB2 edge "
            "cases; increase n_train to include every edge case"
        )
    edge_train = edge_rows
    random_train_count = n_train - len(edge_rows)

    edge_random_overlap_excluded = [0]
    random_duplicate_rows_excluded = [0]
    with tempfile.TemporaryDirectory(prefix="psb2-dedup-", dir=cache) as temporary_dir:
        filtered_random_stream = _exclude_edge_duplicates(
            _read_jsonl(random_path), edge_rows,
            edge_random_overlap_excluded, random_duplicate_rows_excluded,
            Path(temporary_dir) / "seen-random.sqlite3",
        )
        try:
            sampled, random_count = _reservoir_sample(
                filtered_random_stream, random_train_count + n_test, rng
            )
        finally:
            filtered_random_stream.close()
    required = random_train_count + n_test
    if len(sampled) < required:
        raise ValueError(
            f"PSB2 random pool for {problem} has {random_count} rows; "
            f"{required} required for a disjoint split"
        )
    train_random = sampled[:random_train_count]
    test_rows = sampled[random_train_count:]
    return PSB2Split(
        problem=problem,
        train=tuple(edge_train + train_random),
        test=tuple(test_rows),
        edge_count=len(edge_rows),
        random_count=random_count,
        edge_sha256=_sha256(edge_path),
        random_sha256=_sha256(random_path),
        seed=seed,
        edge_random_overlap_excluded_count=edge_random_overlap_excluded[0],
        random_duplicate_rows_excluded_count=random_duplicate_rows_excluded[0],
    )
