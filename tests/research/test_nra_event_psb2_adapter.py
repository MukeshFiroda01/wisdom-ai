from __future__ import annotations

import json
from pathlib import Path
from unittest.mock import patch

import pytest

from research.nra_event.psb2_adapter import (
    PSB2_DATASET_DOI,
    PSB2_DATASET_LICENSE,
    PSB2_DATASET_VERSION,
    _read_jsonl,
    _reservoir_sample,
    load_psb2_split,
    psb2_source_url,
)
import random


def _write_jsonl(path: Path, rows: list[dict]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps(row) + "\n" for row in rows), encoding="utf-8")


def test_reservoir_sample_is_deterministic_and_bounded() -> None:
    rows = ({"id": index} for index in range(1000))
    first, count = _reservoir_sample(rows, 25, random.Random(42))
    second, count_again = _reservoir_sample(
        ({"id": index} for index in range(1000)), 25, random.Random(42)
    )
    assert count == count_again == 1000
    assert first == second
    assert len({row["id"] for row in first}) == 25
    assert all(0 <= row["id"] < 1000 for row in first)


def test_psb2_split_keeps_edge_cases_and_disjoins_random_samples(tmp_path: Path) -> None:
    edge_path = tmp_path / "edge.json"
    random_path = tmp_path / "random.json"
    edge_rows = [{"id": f"edge-{i}"} for i in range(3)]
    random_rows = [{"id": f"random-{i}"} for i in range(100)]
    _write_jsonl(edge_path, edge_rows)
    _write_jsonl(random_path, random_rows)

    def ensure(_cache: Path, _problem: str, kind: str) -> Path:
        return edge_path if kind == "edge" else random_path

    with patch("research.nra_event.psb2_adapter._ensure_dataset", side_effect=ensure):
        first = load_psb2_split("fizz-buzz", tmp_path, n_train=10, n_test=20, seed=7, allow_unverified_dataset=True)
        second = load_psb2_split("fizz-buzz", tmp_path, n_train=10, n_test=20, seed=7, allow_unverified_dataset=True)

    train_ids = {row["id"] for row in first.train}
    test_ids = {row["id"] for row in first.test}
    assert train_ids == {row["id"] for row in second.train}
    assert test_ids == {row["id"] for row in second.test}
    assert {row["id"] for row in edge_rows}.issubset(train_ids)
    assert len(first.train) == 10
    assert len(first.test) == 20
    assert train_ids.isdisjoint(test_ids)
    assert first.random_count == 100
    assert len(first.edge_sha256) == len(first.random_sha256) == 64
    assert first.dataset_version == PSB2_DATASET_VERSION == "1.0.1"
    assert first.dataset_license == PSB2_DATASET_LICENSE == "MIT"
    assert first.dataset_doi == PSB2_DATASET_DOI == "10.5281/zenodo.5084812"


def test_psb2_split_rejects_too_small_random_pool(tmp_path: Path) -> None:
    edge_path = tmp_path / "edge.json"
    random_path = tmp_path / "random.json"
    _write_jsonl(edge_path, [{"id": "edge-1"}])
    _write_jsonl(random_path, [{"id": "random-1"}, {"id": "random-2"}])

    def ensure(_cache: Path, _problem: str, kind: str) -> Path:
        return edge_path if kind == "edge" else random_path

    with patch("research.nra_event.psb2_adapter._ensure_dataset", side_effect=ensure):
        with pytest.raises(ValueError, match="disjoint split"):
            load_psb2_split("fizz-buzz", tmp_path, n_train=2, n_test=2, seed=0, allow_unverified_dataset=True)


def test_jsonl_reader_reports_corrupt_line(tmp_path: Path) -> None:
    path = tmp_path / "broken.json"
    path.write_text('{"id": 1}\nnot-json\n', encoding="utf-8")
    with pytest.raises(ValueError, match="broken.json:2"):
        list(_read_jsonl(path))



@pytest.mark.parametrize(
    "kwargs",
    [
        {"n_train": True, "n_test": 2, "seed": 0},
        {"n_train": 2, "n_test": False, "seed": 0},
        {"n_train": 2, "n_test": 2, "seed": True},
        {"n_train": 2.5, "n_test": 2, "seed": 0},
        {"n_train": 2, "n_test": 2.5, "seed": 0},
        {"n_train": 2, "n_test": 2, "seed": 1.5},
    ],
)
def test_psb2_split_rejects_non_integer_counts_and_seed(tmp_path: Path, kwargs: dict) -> None:
    with pytest.raises(TypeError, match="must be integers"):
        load_psb2_split("gcd", tmp_path, **kwargs, allow_unverified_dataset=True)


@pytest.mark.parametrize("size", [-1, 1.5, True])
def test_reservoir_sample_rejects_invalid_capacity(size: object) -> None:
    with pytest.raises(ValueError, match="non-negative integer"):
        _reservoir_sample([], size, random.Random(0))


def test_psb2_split_excludes_random_rows_that_duplicate_edge_training(tmp_path: Path) -> None:
    edge_path = tmp_path / "edge.json"
    random_path = tmp_path / "random.json"
    edge_rows = [{"id": "edge-1"}, {"id": "edge-2"}]
    random_rows = [
        {"id": "edge-1"},  # Same example appears in both source files.
        {"id": "random-1"}, {"id": "random-2"}, {"id": "random-3"},
        {"id": "random-4"}, {"id": "random-5"},
    ]
    _write_jsonl(edge_path, edge_rows)
    _write_jsonl(random_path, random_rows)

    def ensure(_cache: Path, _problem: str, kind: str) -> Path:
        return edge_path if kind == "edge" else random_path

    with patch("research.nra_event.psb2_adapter._ensure_dataset", side_effect=ensure):
        split = load_psb2_split("fizz-buzz", tmp_path, n_train=2, n_test=3, seed=13, allow_unverified_dataset=True)

    train_keys = {json.dumps(row, sort_keys=True, separators=(",", ":")) for row in split.train}
    test_keys = {json.dumps(row, sort_keys=True, separators=(",", ":")) for row in split.test}
    assert train_keys.isdisjoint(test_keys)
    assert split.edge_random_overlap_excluded_count == 1
    assert split.random_count == 5



def test_psb2_split_deduplicates_repeated_random_rows_before_partition(tmp_path: Path) -> None:
    edge_path = tmp_path / "edge.json"
    random_path = tmp_path / "random.json"
    _write_jsonl(edge_path, [{"id": "edge"}])
    repeated = {"id": "same-random-example"}
    random_rows = [repeated, repeated, {"id": "other-1"}, {"id": "other-2"}, {"id": "other-3"}]
    _write_jsonl(random_path, random_rows)

    def ensure(_cache: Path, _problem: str, kind: str) -> Path:
        return edge_path if kind == "edge" else random_path

    with patch("research.nra_event.psb2_adapter._ensure_dataset", side_effect=ensure):
        split = load_psb2_split("fizz-buzz", tmp_path, n_train=2, n_test=2, seed=23, allow_unverified_dataset=True)

    train_keys = {
        json.dumps(row, sort_keys=True, separators=(",", ":"))
        for row in split.train
    }
    test_keys = {
        json.dumps(row, sort_keys=True, separators=(",", ":"))
        for row in split.test
    }
    assert train_keys.isdisjoint(test_keys)
    assert len(train_keys | test_keys) == 4
    assert split.random_duplicate_rows_excluded_count == 1
    assert split.random_count == 4



def test_psb2_split_excludes_edge_rows_from_random_test_when_all_edges_fit(tmp_path: Path) -> None:
    edge_path = tmp_path / "edge.json"
    random_path = tmp_path / "random.json"
    edge_rows = [{"id": "edge-0"}, {"id": "edge-1"}, {"id": "edge-2"}]
    random_rows = [
        {"id": "edge-1"},  # Duplicate of an edge case must never enter random test.
        {"id": "random-0"}, {"id": "random-1"}, {"id": "random-2"},
    ]
    _write_jsonl(edge_path, edge_rows)
    _write_jsonl(random_path, random_rows)

    def ensure(_cache: Path, _problem: str, kind: str) -> Path:
        return edge_path if kind == "edge" else random_path

    with patch("research.nra_event.psb2_adapter._ensure_dataset", side_effect=ensure):
        split = load_psb2_split("gcd", tmp_path, n_train=3, n_test=2, seed=0, allow_unverified_dataset=True)

    edge_keys = {
        json.dumps(row, sort_keys=True, separators=(",", ":"))
        for row in edge_rows
    }
    test_keys = {
        json.dumps(row, sort_keys=True, separators=(",", ":"))
        for row in split.test
    }
    assert edge_keys.issubset({
        json.dumps(row, sort_keys=True, separators=(",", ":"))
        for row in split.train
    })
    assert edge_keys.isdisjoint(test_keys)
    assert split.edge_random_overlap_excluded_count == 1
    assert split.random_count == 3



def test_psb2_split_rejects_training_budget_smaller_than_edge_set(tmp_path: Path) -> None:
    edge_path = tmp_path / "edge.json"
    random_path = tmp_path / "random.json"
    _write_jsonl(edge_path, [{"id": f"edge-{i}"} for i in range(3)])
    _write_jsonl(random_path, [{"id": f"random-{i}"} for i in range(20)])

    def ensure(_cache: Path, _problem: str, kind: str) -> Path:
        return edge_path if kind == "edge" else random_path

    with patch("research.nra_event.psb2_adapter._ensure_dataset", side_effect=ensure):
        with pytest.raises(ValueError, match="include every edge case"):
            load_psb2_split("fizz-buzz", tmp_path, n_train=2, n_test=5, seed=7, allow_unverified_dataset=True)



def test_psb2_split_uses_temporary_disk_backed_dedup_index(tmp_path: Path, monkeypatch) -> None:
    import research.nra_event.psb2_adapter as adapter

    edge_path = tmp_path / "edge.json"
    random_path = tmp_path / "random.json"
    _write_jsonl(edge_path, [{"id": "edge"}])
    _write_jsonl(random_path, [{"id": f"random-{i}"} for i in range(10)])

    def ensure(_cache: Path, _problem: str, kind: str) -> Path:
        return edge_path if kind == "edge" else random_path

    real_connect = adapter.sqlite3.connect
    databases: list[str] = []

    def tracking_connect(database, *args, **kwargs):
        databases.append(str(database))
        return real_connect(database, *args, **kwargs)

    monkeypatch.setattr(adapter.sqlite3, "connect", tracking_connect)
    with patch("research.nra_event.psb2_adapter._ensure_dataset", side_effect=ensure):
        split = load_psb2_split("fizz-buzz", tmp_path, n_train=3, n_test=4, seed=31, allow_unverified_dataset=True)

    assert len(split.train) == 3
    assert len(split.test) == 4
    assert len(databases) == 1
    assert databases[0] != ":memory:"
    assert str(tmp_path) in databases[0]
    assert not Path(databases[0]).exists()


def test_psb2_split_blocks_unverified_dataset_rights_before_download(tmp_path: Path, monkeypatch) -> None:
    import research.nra_event.psb2_adapter as adapter

    calls = []
    monkeypatch.setattr(adapter, "PSB2_DATASET_LICENSE", "UNVERIFIED")
    monkeypatch.setattr(adapter, "_ensure_dataset", lambda *args: calls.append(args))
    with pytest.raises(PermissionError, match="license is unverified"):
        adapter.load_psb2_split("gcd", tmp_path, n_train=2, n_test=2, seed=0)
    assert calls == []


def test_psb2_dataset_license_is_pinned_to_the_zenodo_record():
    from research.nra_event import psb2_adapter as adapter

    assert adapter.PSB2_DATASET_VERSION == "1.0.1"
    assert adapter.PSB2_DATASET_LICENSE == "MIT"
    assert adapter.PSB2_DATASET_LICENSE_SOURCE == "https://zenodo.org/records/5084812"



@pytest.mark.parametrize(
    ("problem", "kind", "expected"),
    [
        ("gcd", "edge", "https://psb2-datasets.s3.amazonaws.com/PSB2/datasets/gcd/gcd-edge.json"),
        ("gcd", "random", "https://psb2-datasets.s3.amazonaws.com/PSB2/datasets/gcd/gcd-random.json"),
    ],
)
def test_psb2_source_url_is_explicit_and_versioned_by_problem_file(problem, kind, expected):
    assert psb2_source_url(problem, kind) == expected


def test_psb2_source_url_rejects_unknown_problem_or_kind():
    with pytest.raises(ValueError, match="unknown PSB2 problem"):
        psb2_source_url("not-a-psb2-task", "edge")
    with pytest.raises(ValueError, match="source kind"):
        psb2_source_url("gcd", "test")
