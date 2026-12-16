# Non-commutative transformation benchmark

## Question

Can an order-preserving transformation be represented more compactly than an
explicit permutation or dense transition matrix?

## Controlled system

Use the dihedral group action on states modulo n:

- rotation: r(x) = x + 1 (mod n)
- reflection: s(x) = -x (mod n)
- r and s do not commute: s composed with r differs from r composed with s.

Every group element has an exact affine representation x -> a*x+b (mod n),
where a is +1 or -1. This requires two scalar parameters, versus n entries
for an explicit permutation and n^2 entries for a dense permutation matrix.

## Comparators

1. Compact affine composition: O(1) arithmetic per generator.
2. Explicit permutation composition: O(n) work per generator.
3. Dense permutation-matrix composition: O(n^3) arithmetic per generator
   in this simple reference implementation.

All three compute exactly the same transformation. The benchmark checks exact
agreement before reporting timings.

## Scientific limits

This is an algebraically structured, hand-specified representation. It is
not a learned discovery algorithm, does not demonstrate general-purpose
intelligence, and does not establish that arbitrary transformations admit
compact affine encodings. It demonstrates a useful control case: preserving
non-commutative order does not always require dense matrix multiplication.

The next research challenge is to infer compact generators from input/output
demonstrations, detect when the representation is invalid, and compare the
discovery cost plus inference cost against general finite-state learning and
neural baselines. Do not count this benchmark as evidence of transformer
replacement.
