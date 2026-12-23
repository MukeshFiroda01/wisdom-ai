import pytest

from research.nra_event.download_g1_alternative_null_artifacts import (
    FAMILIES,
    MISSING_SHARDS,
    ORIGINAL_PREFIX,
    RETRY_PREFIX,
    SEEDS,
    select_shard_artifacts,
)


def test_retry_artifacts_replace_only_missing_family_seed_shards():
    original = []
    retry = []
    missing = {
        f"{ORIGINAL_PREFIX}{family}-seed-{seed}"
        for family, seed in MISSING_SHARDS
    }
    for seed in SEEDS:
        for family in FAMILIES:
            canonical = f"{ORIGINAL_PREFIX}{family}-seed-{seed}"
            if canonical in missing:
                retry.append({"name": canonical.replace(ORIGINAL_PREFIX, RETRY_PREFIX, 1)})
            else:
                original.append({"name": canonical})
    selected = select_shard_artifacts(original, retry)
    assert len(selected) == 210
    assert len({row["name"] for row in selected}) == 210


def test_missing_retry_shard_is_rejected():
    original = [{"name": f"{ORIGINAL_PREFIX}{family}-seed-{seed}"}
                for seed in SEEDS for family in FAMILIES]
    with pytest.raises(ValueError, match="incomplete G1 shard coverage"):
        select_shard_artifacts(original, [])


def test_duplicate_original_artifacts_keep_newest_complete_upload():
    canonical = f"{ORIGINAL_PREFIX}heteroskedastic_independent-seed-20270102"
    original = [
        {"name": canonical, "created_at": "2026-12-22T14:47:53Z", "id": 1, "size_in_bytes": 238},
        {"name": canonical, "created_at": "2026-12-23T01:34:32Z", "id": 2, "size_in_bytes": 1062},
    ]
    missing = {
        f"{ORIGINAL_PREFIX}{family}-seed-{seed}"
        for family, seed in MISSING_SHARDS
    }
    all_original = [
        {"name": f"{ORIGINAL_PREFIX}{family}-seed-{seed}", "created_at": "2026-12-23T01:00:00Z", "id": 10}
        for seed in SEEDS for family in FAMILIES
        if f"{ORIGINAL_PREFIX}{family}-seed-{seed}" not in missing and
           f"{ORIGINAL_PREFIX}{family}-seed-{seed}" != canonical
    ]
    retry = [
        {"name": f"{RETRY_PREFIX}{family}-seed-{seed}", "created_at": "2026-12-23T02:00:00Z", "id": 20}
        for family, seed in MISSING_SHARDS
    ]
    selected = select_shard_artifacts(all_original + original, retry)
    chosen = next(row for row in selected if row["name"] == canonical)
    assert chosen["id"] == 2
