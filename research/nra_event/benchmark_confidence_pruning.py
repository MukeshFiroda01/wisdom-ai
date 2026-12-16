"""Benchmark confidence-bound pruning against full transitive inference."""
from __future__ import annotations

import argparse
import json
import statistics
import time

from research.nra_event.benchmark_kb_graph_inference import make_graph_kb
from research.nra_event.confidence_pruning import filter_full_results, infer_thresholded


def median_ms(fn, repeats: int) -> float:
    samples = []
    for _ in range(repeats):
        start = time.perf_counter_ns()
        fn()
        samples.append((time.perf_counter_ns() - start) / 1e6)
    return statistics.median(samples)


def run_case(nodes: int, degree: int, threshold: float, repeats: int) -> dict:
    kb = make_graph_kb(nodes, degree)
    expected = filter_full_results(kb.infer("node_0", "is_a"), threshold)
    actual, stats = infer_thresholded(kb, "node_0", "is_a", threshold)
    if actual != expected:
        raise AssertionError("thresholded inference differs from filtered full inference")
    full_ms = median_ms(
        lambda: filter_full_results(kb.infer("node_0", "is_a"), threshold), repeats
    )
    pruned_ms = median_ms(
        lambda: infer_thresholded(kb, "node_0", "is_a", threshold), repeats
    )
    return {
        "nodes": nodes, "degree": degree, "threshold": threshold,
        "returned_results": len(actual),
        "full_filtered_ms": round(full_ms, 5),
        "pruned_ms": round(pruned_ms, 5),
        "speedup": round(full_ms / pruned_ms, 4) if pruned_ms else None,
        **stats,
    }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--nodes", nargs="+", type=int, default=[128, 512])
    parser.add_argument("--degrees", nargs="+", type=int, default=[2, 8])
    parser.add_argument("--thresholds", nargs="+", type=float, default=[0.1, 0.3, 0.5, 0.7])
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    for nodes in args.nodes:
        for degree in args.degrees:
            for threshold in args.thresholds:
                print(json.dumps(
                    run_case(nodes, degree, threshold, args.repeats), sort_keys=True
                ))


if __name__ == "__main__":
    main()
