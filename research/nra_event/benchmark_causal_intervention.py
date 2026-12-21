"""Run the NRA intervention-supported mechanism transfer benchmark."""
from __future__ import annotations

import argparse
import json

from research.nra_event.causal_intervention import run_intervention_transfer


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--seed", type=int, default=31)
    parser.add_argument("--observational-samples", type=int, default=5000)
    parser.add_argument("--intervention-samples", type=int, default=5000)
    parser.add_argument("--test-samples", type=int, default=3000)
    args = parser.parse_args()
    print(json.dumps(run_intervention_transfer(
        args.seed, args.observational_samples,
        args.intervention_samples, args.test_samples
    ), indent=2))


if __name__ == "__main__":
    main()
