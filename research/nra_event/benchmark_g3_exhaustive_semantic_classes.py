"""Finite-domain audit of semantic aliases in the bounded nine-operator DSL.

This is exhaustive over the declared finite input domain and all programs up
to max_depth. It is not a proof of equivalence over arbitrary integers or
unbounded sequence lengths.
"""
from __future__ import annotations

import argparse
import json
from collections import Counter
from itertools import product
from pathlib import Path

from research.nra_event.program_induction import OPERATORS, execute

ALPHABET = (-2, -1, 0, 1, 2)


def finite_input_domain(max_length: int = 3):
    if type(max_length) is not int or max_length < 0:
        raise ValueError("max_length must be a non-negative integer")
    return tuple(
        values
        for length in range(max_length + 1)
        for values in product(ALPHABET, repeat=length)
    )


def audit(max_depth: int = 5, max_input_length: int = 3):
    if type(max_depth) is not int or max_depth < 0:
        raise ValueError("max_depth must be a non-negative integer")
    inputs = finite_input_domain(max_input_length)
    names = tuple(OPERATORS)
    classes = {}
    programs_examined = 0

    for depth in range(max_depth + 1):
        for program in product(names, repeat=depth):
            signature = tuple(execute(program, values) for values in inputs)
            classes.setdefault(signature, []).append(program)
            programs_examined += 1

    nontrivial = [members for members in classes.values() if len(members) > 1]
    sizes = Counter(len(members) for members in nontrivial)
    empty_output_signature = tuple(() for _ in inputs)
    constant_empty_output_programs = classes.get(empty_output_signature, [])
    examples = []
    for members in sorted(nontrivial, key=lambda group: (-len(group), group[0]))[:30]:
        examples.append({
            "class_size": len(members),
            "programs": [list(program) for program in members[:20]],
            "truncated": len(members) > 20,
        })

    return {
        "protocol": {
            "operator_names": list(names),
            "operator_count": len(names),
            "max_program_depth_inclusive": max_depth,
            "max_input_length_inclusive": max_input_length,
            "input_alphabet": list(ALPHABET),
            "input_count": len(inputs),
            "input_domain": "all tuples of length 0..max_input_length over {-2,-1,0,1,2}",
            "equivalence_definition": "two programs share a class iff their complete output tuples match on every declared input",
            "scope": "finite-domain observational equivalence only; not global semantic equivalence over arbitrary integer sequences",
        },
        "programs_examined": programs_examined,
        "distinct_finite_domain_signatures": len(classes),
        "nontrivial_equivalence_class_count": len(nontrivial),
        "programs_in_nontrivial_classes": sum(len(members) for members in nontrivial),
        "alias_excess_program_count": sum(len(members) - 1 for members in nontrivial),
        "largest_equivalence_class_size": max((len(members) for members in nontrivial), default=1),
        "constant_empty_output_program_count": len(constant_empty_output_programs),
        "equivalence_class_size_histogram": {
            str(size): count for size, count in sorted(sizes.items())
        },
        "largest_classes": examples,
        "known_identity_checks": {
            "reverse_twice_is_identity_on_domain": (
                tuple(execute(("reverse", "reverse"), values) for values in inputs)
                == tuple(inputs)
            ),
            "add_one_twice_equals_add_two_on_domain": (
                tuple(execute(("add_one", "add_one"), values) for values in inputs)
                == tuple(execute(("add_two",), values) for values in inputs)
            ),
            "even_then_even_equals_even_on_domain": (
                tuple(execute(("keep_even", "keep_even"), values) for values in inputs)
                == tuple(execute(("keep_even",), values) for values in inputs)
            ),
            "even_then_odd_is_empty_on_domain": all(
                execute(("keep_even", "keep_odd"), values) == () for values in inputs
            ),
            "odd_then_even_is_empty_on_domain": all(
                execute(("keep_odd", "keep_even"), values) == () for values in inputs
            ),
        },
        "warning": "Finite-domain equivalence can miss distinctions outside the sampled input domain. Do not use these signatures as a proof of global equivalence or as a substitute for a sound symbolic decision procedure.",
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--max-depth", type=int, default=5)
    parser.add_argument("--max-input-length", type=int, default=3)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    payload = audit(args.max_depth, args.max_input_length)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(payload, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    print(json.dumps({
        key: payload[key]
        for key in (
            "programs_examined",
            "distinct_finite_domain_signatures",
            "nontrivial_equivalence_class_count",
            "alias_excess_program_count",
            "largest_equivalence_class_size",
            "known_identity_checks",
        )
    }, indent=2))
