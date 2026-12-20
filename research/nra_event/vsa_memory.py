"""Minimal vector-symbolic binding/bundling retrieval experiment."""
from __future__ import annotations
from dataclasses import dataclass
import pickle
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
    if isinstance(count, bool) or not isinstance(count, int) or count < 1:
        raise ValueError("count must be a positive integer")
    if isinstance(dimension, bool) or not isinstance(dimension, int) or dimension < 16:
        raise ValueError("dimension must be an integer of at least 16")
    return rng.choice(np.array([-1, 1], dtype=np.int8), size=(count, dimension))

def encode_bundled_memory(pairs: tuple[tuple[int, int], ...], *, dimension: int = 2048,
                          value_count: int = 64, seed: int = 17) -> BundledMemory:
    if not isinstance(pairs, tuple) or not pairs:
        raise ValueError("pairs must be a non-empty tuple")
    if isinstance(value_count, bool) or not isinstance(value_count, int) or value_count < 1:
        raise ValueError("value_count must be a positive integer")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if any(not isinstance(pair, tuple) or len(pair) != 2 for pair in pairs):
        raise ValueError("each pair must be a (role, value) tuple")
    if isinstance(dimension, bool) or not isinstance(dimension, int) or dimension < 16:
        raise ValueError("dimension must be an integer of at least 16")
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

def flip_bundle_bits(memory: BundledMemory, fraction: float, seed: int = 99) -> BundledMemory:
    """Flip a fraction of nonzero bundled coordinates; zeros have no sign to invert."""
    if isinstance(fraction, bool) or not isinstance(fraction, (int, float)):
        raise ValueError("fraction must be a finite number between zero and one")
    if not np.isfinite(fraction) or not 0.0 <= fraction <= 1.0:
        raise ValueError("fraction must be a finite number between zero and one")
    rng = np.random.default_rng(seed)
    bundle = memory.bundle.copy()
    eligible = np.flatnonzero(bundle)
    count = int(round(eligible.size * fraction))
    if count:
        indices = rng.choice(eligible, size=count, replace=False)
        bundle[indices] *= -1
    return BundledMemory(memory.roles, memory.values, bundle)

def evaluate_retrieval(*, dimension: int, record_count: int, trials: int = 100,
                       noise_fraction: float = 0.0, seed: int = 23) -> dict[str, object]:
    if isinstance(trials, bool) or not isinstance(trials, int) or trials < 1:
        raise ValueError("trials must be a positive integer")
    if isinstance(record_count, bool) or not isinstance(record_count, int) or record_count < 1:
        raise ValueError("record_count must be a positive integer")
    if isinstance(noise_fraction, bool) or not isinstance(noise_fraction, (int, float)) or not np.isfinite(noise_fraction) or not 0.0 <= noise_fraction <= 1.0:
        raise ValueError("noise_fraction must be a finite number between zero and one")
    if isinstance(seed, bool) or not isinstance(seed, int):
        raise ValueError("seed must be an integer")
    if record_count > 32:
        raise ValueError("record_count cannot exceed the 32-role codebook")
    rng = np.random.default_rng(seed)
    correct = 0
    for trial in range(trials):
        roles = rng.choice(32, size=record_count, replace=False)
        values = rng.integers(0, 64, size=record_count)
        pairs = tuple((int(r), int(v)) for r, v in zip(roles, values))
        memory = encode_bundled_memory(pairs, dimension=dimension, value_count=64, seed=seed + trial)
        memory = flip_bundle_bits(memory, noise_fraction, seed + 1000 + trial)
        for role, expected in pairs:
            correct += memory.retrieve(role) == expected
    total = trials * record_count
    return {"dimension": dimension, "records_per_bundle": record_count, "trials": trials,
            "queries": total, "noise_fraction": noise_fraction, "retrieval_accuracy": correct / total,
            "vector_payload_bytes_per_bundle": memory.payload_bytes,
            "baseline": "No exact-dictionary comparison is claimed; only vector retrieval is measured."}

def evaluate_retrieval_multiseed(*, dimension: int, record_count: int, trials: int = 100,
        noise_fraction: float = 0.0, seeds: tuple[int, ...] = (23, 31, 47, 59, 71)) -> dict[str, object]:
    """Aggregate independent seeds; CI is a normal-approximation interval over seed accuracies."""
    if not isinstance(seeds, tuple) or len(seeds) < 2:
        raise ValueError("seeds must be a tuple containing at least two integers")
    if any(isinstance(seed, bool) or not isinstance(seed, int) for seed in seeds):
        raise ValueError("every seed must be an integer")
    if len(set(seeds)) != len(seeds):
        raise ValueError("seeds must be distinct")
    results = [evaluate_retrieval(dimension=dimension, record_count=record_count,
        trials=trials, noise_fraction=noise_fraction, seed=seed) for seed in seeds]
    accuracies = np.asarray([float(r["retrieval_accuracy"]) for r in results], dtype=np.float64)
    mean = float(np.mean(accuracies))
    sd = float(np.std(accuracies, ddof=1))
    half = 1.96 * sd / np.sqrt(len(accuracies))
    return {"dimension": dimension, "records_per_bundle": record_count, "trials_per_seed": trials,
        "seed_count": len(seeds), "seeds": list(seeds), "noise_fraction": noise_fraction,
        "seed_results": results, "mean_retrieval_accuracy": mean,
        "between_seed_standard_deviation": sd,
        "approximate_95_percent_ci": [max(0.0, mean-half), min(1.0, mean+half)],
        "ci_method": "normal approximation across independent seed-level accuracies",
        "vector_payload_bytes_per_bundle": results[0]["vector_payload_bytes_per_bundle"]}


def compare_serialized_storage(memory: BundledMemory, pairs: tuple[tuple[int, int], ...]) -> dict[str, object]:
    """Compare complete VSA and exact-dictionary pickle payload sizes."""
    if not isinstance(memory, BundledMemory):
        raise ValueError("memory must be a BundledMemory")
    if not isinstance(pairs, tuple) or not pairs:
        raise ValueError("pairs must be a non-empty tuple")
    if any(not isinstance(pair, tuple) or len(pair) != 2 for pair in pairs):
        raise ValueError("each pair must be a (role, value) tuple")
    if len({role for role, _ in pairs}) != len(pairs):
        raise ValueError("dictionary keys must be unique")
    if any(isinstance(i, bool) or not isinstance(i, int) or i < 0 for pair in pairs for i in pair):
        raise ValueError("role and value indices must be non-negative integers")
    exact_bytes = len(pickle.dumps(dict(pairs), protocol=5))
    vsa_bytes = len(pickle.dumps((memory.roles, memory.values, memory.bundle), protocol=5))
    return {
        "serialization": "pickle protocol 5",
        "exact_dictionary_bytes": exact_bytes,
        "vsa_full_payload_bytes": vsa_bytes,
        "vsa_to_dictionary_size_ratio": vsa_bytes / exact_bytes,
        "includes_vsa_role_and_value_codebooks": True,
        "includes_python_runtime_heap_overhead": False,
        "includes_energy_or_query_latency": False,
    }
