"""Benchmark truncated-SVD matrix-vector computation against dense BLAS.

This measures approximation quality, factorization cost, query latency, payload,
and arithmetic estimates. It does not claim that arbitrary full-rank matrices
can be compressed losslessly.
"""
from __future__ import annotations

import argparse
import json
import statistics
import time

import numpy as np


def make_matrix(size: int, spectrum: str, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    left, _ = np.linalg.qr(rng.standard_normal((size, size)))
    right, _ = np.linalg.qr(rng.standard_normal((size, size)))
    if spectrum == "flat":
        singular = np.ones(size, dtype=np.float64)
    elif spectrum == "decay":
        singular = np.geomspace(1.0, 1e-4, size)
    else:
        raise ValueError(f"unknown spectrum: {spectrum}")
    return ((left * singular) @ right.T).astype(np.float32)


def factorize(matrix: np.ndarray, rank: int):
    u, singular, vt = np.linalg.svd(matrix, full_matrices=False)
    return (
        u[:, :rank].astype(np.float32),
        singular[:rank].astype(np.float32),
        vt[:rank, :].astype(np.float32),
    )



def randomized_factorize(
    matrix: np.ndarray, rank: int, oversampling: int = 8,
    power_iterations: int = 2, seed: int = 0,
):
    """Approximate leading SVD factors using randomized range finding."""
    if rank <= 0 or rank >= min(matrix.shape):
        raise ValueError("rank must be between 1 and min(matrix.shape)-1")
    if oversampling < 0 or power_iterations < 0:
        raise ValueError("oversampling and power_iterations must be non-negative")
    width = min(rank + oversampling, min(matrix.shape))
    rng = np.random.default_rng(seed)
    omega = rng.standard_normal((matrix.shape[1], width)).astype(matrix.dtype)
    sample = matrix @ omega
    basis, _ = np.linalg.qr(sample, mode="reduced")
    for _ in range(power_iterations):
        left, _ = np.linalg.qr(matrix.T @ basis, mode="reduced")
        basis, _ = np.linalg.qr(matrix @ left, mode="reduced")
    compressed = basis.T @ matrix
    small_u, singular, vt = np.linalg.svd(compressed, full_matrices=False)
    u = basis @ small_u[:, :rank]
    return u.astype(np.float32), singular[:rank].astype(np.float32), vt[:rank].astype(np.float32)


def run_randomized_case(
    size: int, rank: int, spectrum: str, query_count: int, repeats: int,
    seed: int = 1234, oversampling: int = 8, power_iterations: int = 2,
) -> dict:
    matrix = make_matrix(size, spectrum, seed)
    rng = np.random.default_rng(seed + 1)
    vectors = rng.standard_normal((query_count, size)).astype(np.float32)
    build_start = time.perf_counter_ns()
    factors = randomized_factorize(
        matrix, rank, oversampling, power_iterations, seed + 2
    )
    build_ms = (time.perf_counter_ns() - build_start) / 1e6
    expected = [matrix @ vector for vector in vectors]
    actual = [low_rank_matvec(factors, vector) for vector in vectors]
    errors = [
        float(np.linalg.norm(a - b)) / max(float(np.linalg.norm(a)), 1e-12)
        for a, b in zip(expected, actual)
    ]
    dense_ms = median_ms(lambda: [matrix @ v for v in vectors], repeats)
    factor_ms = median_ms(
        lambda: [low_rank_matvec(factors, v) for v in vectors], repeats
    )
    dense_bytes = int(matrix.nbytes)
    factor_bytes = int(sum(item.nbytes for item in factors))
    dense_flops = 2 * size * size * query_count
    factor_flops = 2 * rank * (2 * size + 1) * query_count
    total_ms = build_ms + factor_ms
    return {
        "method": "randomized_svd",
        "size": size, "rank": rank, "spectrum": spectrum,
        "queries": query_count, "oversampling": oversampling,
        "power_iterations": power_iterations,
        "factorization_build_ms": round(build_ms, 4),
        "dense_query_batch_ms": round(dense_ms, 4),
        "low_rank_query_batch_ms": round(factor_ms, 4),
        "low_rank_build_plus_query_ms": round(total_ms, 4),
        "steady_state_speedup": round(dense_ms / factor_ms, 4) if factor_ms else None,
        "amortized_speedup_including_build": round(dense_ms / total_ms, 4) if total_ms else None,
        "mean_relative_l2_error": round(statistics.mean(errors), 8),
        "max_relative_l2_error": round(max(errors), 8),
        "dense_payload_bytes": dense_bytes, "factor_payload_bytes": factor_bytes,
        "payload_ratio_dense_over_factors": round(dense_bytes / factor_bytes, 4),
        "dense_flops_estimate": dense_flops,
        "low_rank_flops_estimate": factor_flops,
        "flops_ratio_dense_over_low_rank": round(dense_flops / factor_flops, 4),
    }


def low_rank_matvec(factors, vector: np.ndarray) -> np.ndarray:
    u, singular, vt = factors
    return u @ (singular * (vt @ vector))


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return statistics.median(samples)


def run_case(size: int, rank: int, spectrum: str, query_count: int,
             repeats: int, seed: int = 1234) -> dict:
    matrix = make_matrix(size, spectrum, seed)
    rng = np.random.default_rng(seed + 1)
    vectors = rng.standard_normal((query_count, size)).astype(np.float32)

    build_start = time.perf_counter_ns()
    factors = factorize(matrix, rank)
    build_ms = (time.perf_counter_ns() - build_start) / 1e6

    dense_outputs = [matrix @ vector for vector in vectors]
    approx_outputs = [low_rank_matvec(factors, vector) for vector in vectors]
    relative_errors = []
    for expected, actual in zip(dense_outputs, approx_outputs):
        denom = float(np.linalg.norm(expected))
        relative_errors.append(
            float(np.linalg.norm(expected - actual)) / max(denom, 1e-12)
        )

    dense_ms = median_ms(lambda: [matrix @ v for v in vectors], repeats)
    low_rank_ms = median_ms(
        lambda: [low_rank_matvec(factors, v) for v in vectors], repeats
    )
    low_rank_total_ms = build_ms + low_rank_ms
    dense_bytes = int(matrix.nbytes)
    factor_bytes = int(sum(item.nbytes for item in factors))
    dense_flops = 2 * size * size * query_count
    low_rank_flops = 2 * rank * (2 * size + 1) * query_count

    return {
        "size": size,
        "rank": rank,
        "spectrum": spectrum,
        "queries": query_count,
        "factorization_build_ms": round(build_ms, 4),
        "dense_query_batch_ms": round(dense_ms, 4),
        "low_rank_query_batch_ms": round(low_rank_ms, 4),
        "low_rank_build_plus_query_ms": round(low_rank_total_ms, 4),
        "steady_state_speedup": round(dense_ms / low_rank_ms, 4) if low_rank_ms else None,
        "amortized_speedup_including_build": round(dense_ms / low_rank_total_ms, 4) if low_rank_total_ms else None,
        "mean_relative_l2_error": round(statistics.mean(relative_errors), 8),
        "max_relative_l2_error": round(max(relative_errors), 8),
        "dense_payload_bytes": dense_bytes,
        "factor_payload_bytes": factor_bytes,
        "payload_ratio_dense_over_factors": round(dense_bytes / factor_bytes, 4),
        "dense_flops_estimate": dense_flops,
        "low_rank_flops_estimate": low_rank_flops,
        "flops_ratio_dense_over_low_rank": round(dense_flops / low_rank_flops, 4),
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--sizes", nargs="+", type=int, default=[128, 256])
    parser.add_argument("--ranks", nargs="+", type=int, default=[8, 16, 32, 64])
    parser.add_argument("--spectra", nargs="+", choices=["flat", "decay"],
                        default=["flat", "decay"])
    parser.add_argument("--query-counts", nargs="+", type=int, default=[1, 10, 100])
    parser.add_argument("--repeats", type=int, default=3)
    parser.add_argument("--methods", nargs="+", choices=["exact", "randomized"], default=["exact", "randomized"])
    parser.add_argument("--oversampling", type=int, default=8)
    parser.add_argument("--power-iterations", type=int, default=2)
    args = parser.parse_args()
    for size in args.sizes:
        for spectrum in args.spectra:
            for rank in args.ranks:
                if rank >= size:
                    continue
                for query_count in args.query_counts:
                    if "exact" in args.methods:
                        print(json.dumps(
                            {"method": "exact_svd", **run_case(size, rank, spectrum, query_count, args.repeats)},
                            sort_keys=True,
                        ))
                    if "randomized" in args.methods:
                        print(json.dumps(
                            run_randomized_case(
                                size, rank, spectrum, query_count, args.repeats,
                                oversampling=args.oversampling,
                                power_iterations=args.power_iterations,
                            ),
                            sort_keys=True,
                        ))


if __name__ == "__main__":
    main()
