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
