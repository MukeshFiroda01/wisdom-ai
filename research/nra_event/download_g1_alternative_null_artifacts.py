"""Download and validate the 210 G1 alternative-null family/seed artifacts.

The previous GitHub Actions aggregation hit a secondary API rate limit while
fetching 210 artifacts in parallel. This downloader fetches sequentially with
backoff, replaces the ten timed-out original shards with their retry artifacts,
and verifies exact 30-seed × seven-family coverage before aggregation.
"""
from __future__ import annotations

import argparse
import io
import json
import re
import time
import zipfile
from pathlib import Path
from typing import Iterable

import requests

from research.nra_event.benchmark_contextual_alternative_nulls import FAMILIES

SEEDS = (20261231, *range(20270101, 20270130))
MISSING_SHARDS = (
    ("heteroskedastic_independent", 20270103),
    ("heteroskedastic_independent", 20270104),
    ("heteroskedastic_correlated", 20270108),
    ("smooth_nonlinear", 20270109),
    ("heavy_tail_contamination", 20270110),
    ("smooth_nonlinear", 20270112),
    ("heavy_tail_contamination", 20270117),
    ("heteroskedastic_correlated", 20270119),
    ("heteroskedastic_independent", 20270121),
    ("smooth_nonlinear", 20270129),
)
ORIGINAL_PREFIX = "nra-g1-alternative-null-"
RETRY_PREFIX = "nra-g1-alternative-null-retry-"


def expected_names() -> set[str]:
    return {
        f"{ORIGINAL_PREFIX}{family}-seed-{seed}"
        for seed in SEEDS
        for family in FAMILIES
    }


def canonical_name(name: str) -> str | None:
    if name.startswith(RETRY_PREFIX):
        return ORIGINAL_PREFIX + name[len(RETRY_PREFIX):]
    if name.startswith(ORIGINAL_PREFIX):
        return name
    return None


def select_shard_artifacts(original: Iterable[dict], retry: Iterable[dict]) -> list[dict]:
    expected = expected_names()
    missing = {
        f"{ORIGINAL_PREFIX}{family}-seed-{seed}"
        for family, seed in MISSING_SHARDS
    }
    selected: dict[str, dict] = {}
    for artifact in original:
        name = artifact.get("name", "")
        canonical = canonical_name(name)
        if canonical in expected and canonical not in missing and name.startswith(ORIGINAL_PREFIX):
            current = selected.get(canonical)
            if current is None or (
                artifact.get("created_at", "") > current.get("created_at", "")
            ):
                selected[canonical] = artifact
    for artifact in retry:
        name = artifact.get("name", "")
        canonical = canonical_name(name)
        if canonical in expected and canonical in missing and name.startswith(RETRY_PREFIX):
            current = selected.get(canonical)
            if current is None or (
                artifact.get("created_at", "") > current.get("created_at", "")
            ):
                selected[canonical] = artifact
    absent = sorted(expected - set(selected))
    extra = sorted(set(selected) - expected)
    if absent or extra or len(selected) != 210:
        raise ValueError(
            f"incomplete G1 shard coverage: selected={len(selected)}, "
            f"missing={absent[:10]}, unexpected={extra[:10]}"
        )
    return [selected[name] for name in sorted(expected)]


def _get(session: requests.Session, url: str, token: str, *, stream: bool = False):
    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }
    for attempt in range(8):
        response = session.get(url, headers=headers, timeout=120, stream=stream)
        if response.status_code in (403, 429):
            retry_after = response.headers.get("Retry-After")
            delay = float(retry_after) if retry_after else min(15 * (2 ** attempt), 180)
            response.close()
            time.sleep(delay)
            continue
        response.raise_for_status()
        return response
    raise RuntimeError(f"GitHub API rate limit persisted after retries: {url}")


def _list_artifacts(session, repo: str, run_id: int, token: str) -> list[dict]:
    rows = []
    page = 1
    total = None
    while total is None or len(rows) < total:
        url = (
            f"https://api.github.com/repos/{repo}/actions/runs/{run_id}/artifacts"
            f"?per_page=100&page={page}"
        )
        payload = _get(session, url, token).json()
        total = payload["total_count"]
        rows.extend(payload["artifacts"])
        page += 1
        time.sleep(0.25)
    return rows


def download_and_extract(
    session: requests.Session, artifact: dict, token: str, output: Path, canonical: str
) -> dict:
    url = artifact.get("archive_download_url") or artifact.get("url", "").rstrip("/") + "/zip"
    response = _get(session, url, token)
    archive = zipfile.ZipFile(io.BytesIO(response.content))
    members = [name for name in archive.namelist() if name.endswith(".json")]
    if len(members) != 1:
        raise ValueError(f"{artifact['name']} contains {len(members)} JSON files")
    payload = json.loads(archive.read(members[0]))
    family_rows = payload.get("results", [])
    if len(family_rows) != 1:
        raise ValueError(f"{artifact['name']} does not contain exactly one family result")
    family = family_rows[0].get("family")
    seed_list = payload.get("protocol", {}).get("seeds", [])
    seed = seed_list[0] if len(seed_list) == 1 else None
    expected_family, expected_seed = canonical[len(ORIGINAL_PREFIX):].rsplit("-seed-", 1)
    if family != expected_family or seed != int(expected_seed):
        raise ValueError(
            f"artifact payload mismatch for {canonical}: family={family}, seed={seed}"
        )
    destination = output / f"{canonical}.json"
    destination.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    return {"artifact": artifact["name"], "canonical": canonical, "bytes": destination.stat().st_size}


def download_run_pair(
    repo: str, original_run_id: int, retry_run_id: int, token: str, output: Path
) -> dict:
    output.mkdir(parents=True, exist_ok=True)
    session = requests.Session()
    original = _list_artifacts(session, repo, original_run_id, token)
    retry = _list_artifacts(session, repo, retry_run_id, token)
    selected = select_shard_artifacts(original, retry)
    downloaded = []
    for index, artifact in enumerate(selected, start=1):
        canonical = canonical_name(artifact["name"])
        downloaded.append(download_and_extract(session, artifact, token, output, canonical))
        if index % 5 == 0:
            print(f"Downloaded {index}/210 G1 shards", flush=True)
        time.sleep(0.35)
    return {
        "original_run_id": original_run_id,
        "retry_run_id": retry_run_id,
        "original_artifacts_listed": len(original),
        "retry_artifacts_listed": len(retry),
        "selected_shards": len(downloaded),
        "json_files_written": len(list(output.glob("*.json"))),
        "families": list(FAMILIES),
        "seeds": list(SEEDS),
        "downloaded": downloaded,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--repo", required=True)
    parser.add_argument("--original-run-id", type=int, required=True)
    parser.add_argument("--retry-run-id", type=int, required=True)
    parser.add_argument("--token", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    result = download_run_pair(
        args.repo, args.original_run_id, args.retry_run_id, args.token, args.output
    )
    print(json.dumps({k: v for k, v in result.items() if k != "downloaded"}, indent=2))


if __name__ == "__main__":
    main()
