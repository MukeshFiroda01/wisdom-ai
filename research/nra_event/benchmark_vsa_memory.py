"""Multi-seed sweep of vector-symbolic bundle retrieval accuracy and payload."""
from __future__ import annotations
import argparse
import json
from research.nra_event.vsa_memory import evaluate_retrieval_multiseed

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
    print(json.dumps(results, indent=2))

if __name__ == "__main__":
    main()
