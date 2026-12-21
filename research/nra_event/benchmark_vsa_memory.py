"""Multi-seed sweep of vector-symbolic bundle retrieval accuracy and payload."""
from __future__ import annotations
import argparse
import json
from research.nra_event.vsa_memory import (encode_bundled_memory, evaluate_retrieval_multiseed, compare_serialized_storage)

def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--dimensions", nargs="+", type=int, default=[512, 1024, 2048, 4096])
    parser.add_argument("--records", nargs="+", type=int, default=[2, 4, 8, 16])
    parser.add_argument("--noise", nargs="+", type=float, default=[0.0, 0.01, 0.05])
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--seeds", nargs="+", type=int, default=[23, 31, 47, 59, 71])
    args = parser.parse_args()
    results = [evaluate_retrieval_multiseed(dimension=d, record_count=k, trials=args.trials,
        noise_fraction=n, seeds=tuple(args.seeds))
        for d in args.dimensions for k in args.records for n in args.noise]
    import numpy as np
    storage = []
    for dimension in args.dimensions:
        for seed in args.seeds:
            for count in args.records:
                if count > 32:
                    continue
                rng = np.random.default_rng(seed)
                roles = rng.choice(32, size=count, replace=False)
                values = rng.integers(0, 64, size=count)
                pairs = tuple((int(role), int(value)) for role, value in zip(roles, values))
                memory = encode_bundled_memory(pairs, dimension=dimension, seed=seed)
                storage.append({"dimension": dimension, "seed": seed, "records": count, **compare_serialized_storage(memory, pairs)})
    print(json.dumps({"retrieval_sweep": results, "serialized_storage_comparison": storage}, indent=2))

if __name__ == "__main__":
    main()
