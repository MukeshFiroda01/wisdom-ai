# Bounded Euclidean GCD synthesis: proof obligations

## Purpose and scope

This note separates (1) the mathematical correctness of a particular Euclidean program from
(2) evidence that the demonstration-driven synthesiser actually returns that program.
It does not turn finite synthesis experiments into a proof about every program the synthesiser
might return, and it does not establish any of the seven NRA gates by itself.

## Candidate program

For integer inputs \(x,y\), the intended candidate has these exact components:

1. Initialisation: \(a\leftarrow |x|\), \(b\leftarrow |y|\).
2. Guard: \(a\ne 0\), represented either by an explicit inequality or by the DSL's integer-truthiness guard. Since the state is integer-valued, both evaluate to true exactly when \(a\ne0\).
3. Simultaneous transition: \((a,b)\leftarrow (b\bmod a,a)\).
4. Return: \(|b|\).

The transition uses Euclidean remainder with a positive divisor because the initial state
has \(a,b\ge 0\), and the transition preserves non-negativity.

## Preconditions and semantic assumptions

- Inputs \(x,y\) are mathematical integers.
- Absolute value is the usual integer absolute value.
- For \(a>0\), remainder satisfies \(b=q a+r\) for integers \(q,r\), with
  \(0\le r<a\).
- Assignment is simultaneous: both right-hand sides are evaluated in the old state.
- The mathematical proof concerns unbounded execution. A finite interpreter step limit is
  an execution resource bound, not part of the Euclidean algorithm's mathematical semantics.

## Partial-correctness invariant

At the start of every loop iteration:

\[
a\ge 0,\qquad b\ge 0,\qquad \gcd(a,b)=\gcd(|x|,|y|).
\]

Initialisation establishes the invariant because \(a=|x|\), \(b=|y|\).

For an active iteration, \(a>0\). By Euclidean division, write
\(b=q a+r\), where \(0\le r<a\). The next state is \((a',b')=(r,a)\).
Therefore \(a',b'\ge0\), and

\[
\gcd(a',b')=\gcd(r,a)
=\gcd(b-qa,a)
=\gcd(b,a)
=\gcd(a,b).
\]

Thus the invariant is preserved. At loop exit, \(a=0\), so the invariant gives

\[
\gcd(|x|,|y|)=\gcd(0,b)=b=|b|.
\]

This includes \((x,y)=(0,0)\), where the loop is skipped and the returned value is zero.

## Termination argument

Use the natural-number variant \(V(a,b)=a\). Whenever the guard is true, \(a>0\).
The next first component is \(a'=b\bmod a\), and hence

\[
0\le a'<a.
\]

The variant strictly decreases in \(\mathbb N\), so the unbounded mathematical loop
terminates after finitely many iterations. A coarse bound is at most the initial \(|x|\)
iterations; sharper logarithmic bounds follow from the Fibonacci worst case for Euclid's
algorithm.

## Interpreter-budget qualification

The repository's bounded interpreters enforce a finite step budget. The proof above does not
prove that every integer input completes under a fixed budget such as 1,000 steps.
For any fixed iteration cap, sufficiently large Fibonacci-adjacent inputs can require more
Euclidean iterations than that cap. Therefore claims must distinguish:

- **Mathematical termination:** established for the exact candidate program by the variant.
- **Bounded execution success:** established only for inputs whose execution stays within
  the configured step budget.
- **Synthesis identification:** not established universally by a finite set of demonstrations.

## Structural certificate and remaining limitations

The repository now contains `euclidean_gcd_certificate.py`, a structural checker for this
canonical schema. It accepts the explicit \(a\ne0\) guard and the equivalent integer-truthiness
form, and checks absolute-value initialisation, the exact simultaneous Euclidean transition,
and the absolute-value return expression. The test suite includes positive canonical-AST and
actual-synthesis checks, plus negative checks for altered guards, initialisation, transition,
return expressions, and extra updates.

A successful certificate establishes that the returned AST matches this proof rule, subject
to the stated DSL semantics. It does not independently verify the interpreter implementation,
prove that the synthesiser always finds a correct program, certify arbitrary semantically
equivalent ASTs, or remove the finite execution-budget limitation. Those claims require
separate evidence.
