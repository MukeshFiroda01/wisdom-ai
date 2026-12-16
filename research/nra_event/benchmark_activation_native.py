"""Native compiled event-update benchmark against dense and CSR recomputation."""
from __future__ import annotations

import argparse
import json
import random
import statistics
import time
from dataclasses import dataclass

import numpy as np
from numba import njit
from scipy.sparse import csr_matrix


@njit
def _apply_event_batch(
    sources, states, indptr, targets, weights, active, scores, outputs,
    marks, touched, delta_values, epoch, threshold,
):
    touched_count = 0
    for i in range(len(sources)):
        source = sources[i]
        new_state = states[i]
        if active[source] == new_state:
            continue
        sign = 1.0 if new_state else -1.0
        active[source] = new_state
        for edge in range(indptr[source], indptr[source + 1]):
            target = targets[edge]
            scores[target] += sign * weights[edge]
            if marks[target] != epoch:
                marks[target] = epoch
                touched[touched_count] = target
                touched_count += 1

    delta_count = 0
    for i in range(touched_count):
        target = touched[i]
        new_output = scores[target] >= threshold
        if new_output != outputs[target]:
            outputs[target] = new_output
            touched[delta_count] = target
            delta_values[delta_count] = new_output
            delta_count += 1
    return delta_count


@dataclass
class NativeState:
    indptr: np.ndarray
    targets: np.ndarray
    weights: np.ndarray
    active: np.ndarray
    scores: np.ndarray
    outputs: np.ndarray
    marks: np.ndarray
    touched: np.ndarray
    delta_values: np.ndarray
    epoch: int
    threshold: float

    def update_deltas(self, changes: list[tuple[int, bool]]) -> dict[int, bool]:
        if not changes:
            return {}
        self.epoch += 1
        sources = np.asarray([x[0] for x in changes], dtype=np.int32)
        states = np.asarray([x[1] for x in changes], dtype=np.bool_)
        count = _apply_event_batch(
            sources, states, self.indptr, self.targets, self.weights,
            self.active, self.scores, self.outputs, self.marks, self.touched,
            self.delta_values, self.epoch, self.threshold,
        )
        return {
            int(self.touched[i]): bool(self.delta_values[i])
            for i in range(count)
        }

    def update(self, changes: list[tuple[int, bool]]) -> np.ndarray:
        self.update_deltas(changes)
        return self.outputs.copy()


def build_native_state(n: int, edges: list[tuple[int, int, float]],
                       initial: list[int], threshold: float) -> NativeState:
    counts = np.zeros(n, dtype=np.int64)
    for source, _target, _weight in edges:
        counts[source] += 1
    indptr = np.empty(n + 1, dtype=np.int64)
    indptr[0] = 0
    np.cumsum(counts, out=indptr[1:])
    targets = np.fromiter((e[1] for e in edges), dtype=np.int32)
    weights = np.fromiter((e[2] for e in edges), dtype=np.float32)
    active = np.zeros(n, dtype=np.bool_)
    active[initial] = True
    scores = np.zeros(n, dtype=np.float32)
    for source in initial:
        for edge in range(indptr[source], indptr[source + 1]):
            scores[targets[edge]] += weights[edge]
    outputs = scores >= threshold
    return NativeState(
        indptr, targets, weights, active, scores, outputs,
        np.zeros(n, dtype=np.int64), np.empty(n, dtype=np.int32),
        np.empty(n, dtype=np.bool_), 0, threshold,
    )


def _median(factory, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        operation = factory()
        start = time.perf_counter()
        operation()
        samples.append((time.perf_counter() - start) * 1000)
    return round(statistics.median(samples), 4)


def _build_median(factory, repeats: int):
    samples, value = [], None
    for _ in range(repeats):
        start = time.perf_counter()
        value = factory()
        samples.append((time.perf_counter() - start) * 1000)
    return value, round(statistics.median(samples), 4)


def run_case(n: int, degree: int, active_fraction: float,
             changed_fraction: float, repeats: int, seed: int) -> dict:
    rng = random.Random(seed + n + degree)
    edges = []
    for source in range(n):
        # Sampling from range(n - 1) avoids rebuilding an O(n)-sized
        # candidate list for every source; map around the omitted self-loop.
        for candidate in rng.sample(range(n - 1), min(degree, n - 1)):
            target = candidate if candidate < source else candidate + 1
            edges.append((source, target, 0.25))

    active_count = max(1, min(n - 1, round(n * active_fraction)))
    initial = sorted(rng.sample(range(n), active_count))
    initial_set = set(initial)
    inactive = [x for x in range(n) if x not in initial_set]
    changed_count = max(1, min(len(inactive), round(n * changed_fraction)))
    changed = rng.sample(inactive, changed_count)
    changes = [(node, True) for node in changed]
    threshold = 0.3

    # Compile before timing. The first-call compilation cost is reported separately.
    warm = build_native_state(n, edges, initial, threshold)
    compile_start = time.perf_counter()
    warm.update_deltas(changes[:1])
    compile_ms = round((time.perf_counter() - compile_start) * 1000, 4)

    native, native_build_ms = _build_median(
        lambda: build_native_state(n, edges, initial, threshold), repeats
    )

    from research.nra_event.incremental_activation import IncrementalActivation

    def build_python():
        return IncrementalActivation(n, edges, threshold, initial)

    python_state, python_build_ms = _build_median(build_python, repeats)

    src = np.fromiter((e[0] for e in edges), dtype=np.int32)
    dst = np.fromiter((e[1] for e in edges), dtype=np.int32)
    weights = np.fromiter((e[2] for e in edges), dtype=np.float32)
    dense = np.zeros((n, n), dtype=np.float32)
    dense[dst, src] = weights
    sparse = csr_matrix((weights, (dst, src)), shape=(n, n), dtype=np.float32)
    initial_vector = np.zeros(n, dtype=np.float32)
    initial_vector[initial] = 1.0
    expected = (sparse @ (initial_vector + np.isin(np.arange(n), changed).astype(np.float32))) >= threshold

    check_native = build_native_state(n, edges, initial, threshold)
    before = check_native.outputs.copy()
    delta = check_native.update_deltas(changes)
    reconstructed = before.copy()
    for target, value in delta.items():
        reconstructed[target] = value
    python_check = build_python()
    python_outputs = np.asarray(python_check.update(changes), dtype=bool)
    dense_expected = (dense @ (initial_vector + np.isin(
        np.arange(n), changed
    ).astype(np.float32))) >= threshold
    if not (np.array_equal(reconstructed, expected)
            and np.array_equal(python_outputs, expected)
            and np.array_equal(dense_expected, expected)):
        raise AssertionError("Activation backends are not exactly equivalent.")

    def native_delta_factory():
        state = build_native_state(n, edges, initial, threshold)
        return lambda: state.update_deltas(changes)

    def native_full_factory():
        state = build_native_state(n, edges, initial, threshold)
        return lambda: state.update(changes)

    def python_factory():
        state = build_python()
        return lambda: state.update(changes)

    def dense_factory():
        active_vec = initial_vector.copy()
        return lambda: (active_vec.__setitem__(changed, 1.0), dense @ active_vec >= threshold)

    def csr_factory():
        active_vec = initial_vector.copy()
        return lambda: (active_vec.__setitem__(changed, 1.0), sparse @ active_vec >= threshold)

    return {
        "nodes": n, "edges": len(edges), "degree": degree,
        "initial_active_fraction": round(active_count / n, 4),
        "changed_sources": changed_count,
        "changed_fraction": round(changed_count / n, 4),
        "exact_output_equivalence": True,
        "numba_first_call_compile_plus_update_ms": compile_ms,
        "build_ms": {
            "numba_native_state": native_build_ms,
            "python_incremental_state": python_build_ms,
        },
        "update_ms": {
            "numba_native_sparse_delta": _median(native_delta_factory, repeats),
            "numba_native_full_output": _median(native_full_factory, repeats),
            "python_incremental_full_output": _median(python_factory, repeats),
            "numpy_dense_blas": _median(dense_factory, repeats),
            "scipy_csr": _median(csr_factory, repeats),
        },
        "payload_bytes": {
            "dense": int(dense.nbytes),
            "csr": int(sparse.data.nbytes + sparse.indices.nbytes + sparse.indptr.nbytes),
            "native_arrays": int(native.indptr.nbytes + native.targets.nbytes
                                 + native.weights.nbytes + native.active.nbytes
                                 + native.scores.nbytes + native.outputs.nbytes
                                 + native.marks.nbytes + native.touched.nbytes
                                 + native.delta_values.nbytes),
        },
        "note": "Synthetic graph. Numba compile is excluded from steady-state update; "
                "array payload excludes Python wrapper/process RSS and allocator overhead.",
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[256, 1024, 4096])
    parser.add_argument("--degrees", nargs="+", type=int, default=[4, 16])
    parser.add_argument("--active-fractions", nargs="+", type=float, default=[0.01, 0.25])
    parser.add_argument("--changed-fractions", nargs="+", type=float,
                        default=[0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1.0])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=71)
    args = parser.parse_args()
    results = [
        run_case(n, d, a, c, args.repeats, args.seed)
        for n in args.sizes for d in args.degrees
        for a in args.active_fractions for c in args.changed_fractions
    ]
    print(json.dumps(results, indent=2))


if __name__ == "__main__":
    main()
