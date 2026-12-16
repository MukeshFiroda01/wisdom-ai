"""Compare compact affine, explicit permutation and dense matrix composition."""
from __future__ import annotations

import argparse
import json
import random
from time import perf_counter

from research.nra_event.noncommutative_transforms import (
    affine_permutation,
    affine_word,
    dense_matrix_word,
    matrix_permutation,
    permutation_word,
)


def run(moduli: list[int], lengths: list[int], repeats: int, seed: int) -> dict:
    rng = random.Random(seed)
    rows = []
    for modulus in moduli:
        for length in lengths:
            words = [
                tuple(rng.randrange(2) for _ in range(length))
                for _ in range(repeats)
            ]
            timings = {}
            outputs = {}
            for name, function in (
                ("compact_affine", lambda w: affine_permutation(affine_word(w, modulus), modulus)),
                ("explicit_permutation", lambda w: permutation_word(w, modulus)),
                ("dense_matrix", lambda w: matrix_permutation(dense_matrix_word(w, modulus))),
            ):
                start = perf_counter()
                result = [function(word) for word in words]
                timings[name] = perf_counter() - start
                outputs[name] = result
            exact = outputs["compact_affine"] == outputs["explicit_permutation"] == outputs["dense_matrix"]
            rows.append({
                "modulus": modulus,
                "sequence_length": length,
                "repeats": repeats,
                "exact_agreement": exact,
                "timings_seconds": timings,
                "compact_representation_parameters": 2,
                "explicit_permutation_entries": modulus,
                "dense_matrix_entries": modulus * modulus,
            })
    return {"benchmark": "noncommutative_dihedral_composition", "seed": seed, "results": rows}


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--moduli", nargs="+", type=int, default=[5, 11, 23])
    parser.add_argument("--lengths", nargs="+", type=int, default=[32, 128, 512])
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--seed", type=int, default=0)
    args = parser.parse_args()
    if args.repeats < 1:
        parser.error("--repeats must be positive")
    print(json.dumps(run(args.moduli, args.lengths, args.repeats, args.seed), indent=2))


if __name__ == "__main__":
    main()
