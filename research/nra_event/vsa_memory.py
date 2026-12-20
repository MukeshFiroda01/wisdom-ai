"""Minimal vector-symbolic binding/bundling retrieval experiment.

This is a representation baseline, not a complete NRA memory system.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from numpy.typing import NDArray

VectorArray = NDArray[np.int8]


@dataclass(frozen=True)
class BundledMemory:
    roles: VectorArray
    values: VectorArray
    bundle: NDArray[np.int32]

    @property
    def payload_bytes(self) -> int:
        return int(self.roles.nbytes + self.values.nbytes + self.bundle.nbytes)

    def retrieve(self, role_index: int) -> int:
        if isinstance(role_index, bool) or not isinstance(role_index, int):
            raise ValueError("role_index must be an integer")
        if not 0 <= role_index < self.roles.shape[0]:
            raise ValueError("role_index is outside the role codebook")
        unbound = self.bundle * self.roles[role_index].astype(np.int32)
        scores = self.values.astype(np.int32) @ unbound
        return int(np.argmax(scores))


def _codebook(rng: np.random.Generator, count: int, dimension: int) -> VectorArray:
    if count < 1 or dimension < 16:
        raise ValueError("count must be positive and dimension at least 16")
    return rng.choice(np.array([-1, 1], dtype=np.int8), size=(count, dimension))


def encode_bundled_memory(
    pairs: tuple[tuple[int, int], ...],
    *,
    dimension: int = 2048,
    value_count: int = 64,
    seed: int = 17,
) -> BundledMemory:
    if not pairs:
        raise ValueError("at least one role/value pair is required")
    if len({role for role, _ in pairs}) != len(pairs):
        raise ValueError("roles must be unique within one bundle")
    if any(isinstance(i, bool) or not isinstance(i, int) or i < 0 for pair in pairs for i in pair):
        raise ValueError("role and value indices must be non-negative integers")
    if max(value for _, value in pairs) >= value_count:
        raise ValueError("value index exceeds value_count")
    rng = np.random.default_rng(seed)
    roles = _codebook(rng, max(role for role, _ in pairs) + 1, dimension)
    values = _codebook(rng, value_count, dimension)
    bundle = np.zeros(dimension, dtype=np.int32)
    for role, value in pairs:
        bundle += roles[role].astype(np.int32) * values[value].astype(np.int32)
    return BundledMemory(roles, values, bundle)


def flip_bundle_bits(
    memory: BundledMemory, fraction: float, seed: int = 99
) -> BundledMemory:
    if not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must be between zero and one")
    rng = np.random.default_rng(seed)
    bundle = memory.bundle.copy()
    count = int(round(bundle.size * fraction))
    if count:
        indices = rng.choice(bundle.size, size=count, replace=False)
        nonzero = bundle[indices] != 0
        bundle[indices[nonzero]] *= -1
    return BundledMemory(memory.roles, memory.values, bundle)


def evaluate_retrieval(
    *,
    dimension: int,
    record_count: int,
    trials: int = 100,
    noise_fraction: float = 0.0,
    seed: int = 23,
) -> dict[str, object]:
    if trials < 1 or record_count < 1:
        raise ValueError("trials and record_count must be positive")
    if not 0.0 <= noise_fraction <= 1.0:
        raise ValueError("noise_fraction must be between zero and one")
    rng = np.random.default_rng(seed)
    correct = 0
    for trial in range(trials):
        roles = rng.choice(32, size=record_count, replace=False)
        values = rng.integers(0, 64, size=record_count)
        pairs = tuple((int(r), int(v)) for r, v in zip(roles, values))
        memory = encode_bundled_memory(
            pairs, dimension=dimension, value_count=64, seed=seed + trial
        )
        memory = flip_bundle_bits(memory, noise_fraction, seed + 1000 + trial)
        lookup = dict(pairs)
        for role, expected in lookup.items():
            correct += memory.retrieve(role) == expected
    total = trials * record_count
    # Recompute payload for the final trial; dimensions and codebook sizes are fixed.
    return {
        "dimension": dimension,
        "records_per_bundle": record_count,
        "trials": trials,
        "queries": total,
        "noise_fraction": noise_fraction,
        "retrieval_accuracy": correct / total,
        "vector_payload_bytes_per_bundle": memory.payload_bytes,
        "baseline": "No exact-dictionary comparison is claimed; only vector retrieval is measured.",
    }
