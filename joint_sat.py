"""Search ternary prefixes or substitutions satisfying several stride projections."""
import argparse
from itertools import accumulate, combinations, product
import json
from math import lcm
from pathlib import Path
import sys
from time import monotonic

from morphism import TRIPLES
from pilot import square_free


QUINTUPLES = tuple(word for word in product(range(3), repeat=5) if square_free(word))


def test_words(lengths):
    if len(lengths) == 1:
        return ((0,),)
    return TRIPLES if len(set(lengths)) == 1 else QUINTUPLES


def check(images, strides):
    words = test_words(tuple(map(len, images)))
    return all(
        square_free("".join(images[letter][::stride] for letter in word))
        for stride in strides
        for word in words
    )


def square_comparisons(lengths, stride, words, period_cap=None, images=None):
    """Yield comparison pairs from every potential square in the finite test."""
    offsets = tuple(accumulate((0, *lengths)))
    for word in words:
        projected = tuple(index for image in word
                          for index in range(offsets[image], offsets[image + 1], stride))
        letters = None if images is None else "".join(images[i][::stride] for i in word)
        maximum = len(projected) // 2
        if period_cap is not None:
            maximum = min(maximum, period_cap)
        for period in range(1, maximum + 1):
            for start in range(len(projected) - 2 * period + 1):
                if letters is not None and (
                    letters[start:start + period] != letters[start + period:start + 2 * period]
                ):
                    continue
                yield tuple(zip(projected[start:start + period],
                                projected[start + period:start + 2 * period]))


def search(lengths, strides, conflicts, solver_name, initial_period=None):
    from pysat.solvers import Solver

    def color(position, letter):
        return position * 3 + letter + 1

    offsets = tuple(accumulate((0, *lengths)))
    words = test_words(lengths)
    difference = {}
    seen = set()
    start = monotonic()
    with Solver(name=solver_name) as solver:
        for position in range(offsets[-1]):
            letters = [color(position, letter) for letter in range(3)]
            solver.add_clause(letters)
            for first, second in combinations(letters, 2):
                solver.add_clause([-first, -second])
        solver.add_clause([color(0, 0)])
        if 1 in strides:
            solver.add_clause([color(1, 1)])

        def add_constraints(period_cap=None, images=None):
            for stride in strides:
                for comparisons in square_comparisons(lengths, stride, words, period_cap, images):
                    clause = set()
                    for first, second in comparisons:
                        if first == second:
                            continue
                        pair = tuple(sorted((first, second)))
                        if pair not in difference:
                            variable = 3 * offsets[-1] + len(difference) + 1
                            difference[pair] = variable
                            for letter in range(3):
                                solver.add_clause([-variable, -color(first, letter),
                                                   -color(second, letter)])
                        clause.add(difference[pair])
                    key = frozenset(clause)
                    if key not in seen:
                        seen.add(key)
                        solver.add_clause(sorted(key))

        def decode():
            positive = set(solver.get_model())
            return [
                "".join(str(next(letter for letter in range(3)
                                 if color(position, letter) in positive))
                        for position in range(offsets[image], offsets[image + 1]))
                for image in range(len(lengths))
            ]

        add_constraints(initial_period)
        encoded = monotonic()
        iterations = 0
        status = None
        images = None
        while iterations < 300:
            remaining = conflicts - solver.accum_stats()["conflicts"]
            if remaining <= 0:
                break
            iterations += 1
            solver.conf_budget(remaining)
            decision = solver.solve_limited()
            if decision is not True:
                status = decision
                break
            candidate = decode()
            if check(candidate, strides):
                status = True
                images = candidate
                break
            if initial_period is None:
                raise AssertionError("SAT assignment failed independent replay")
            previous = len(seen)
            add_constraints(images=candidate)
            if previous == len(seen):
                raise AssertionError("Independent replay found a violation without a new clause")

        result = dict(image_lengths=lengths, square_clauses=len(seen),
                      difference_variables=len(difference), encode_seconds=encoded - start,
                      solve_seconds=monotonic() - encoded, stats=solver.accum_stats(),
                      iterations=iterations,
                      status={True: "sat", False: "unsat", None: "budget_reached"}[status])
        if images is not None:
            if len(images) == 1:
                result["prefix"] = images[0]
            else:
                result["images"] = images
        return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--strides", nargs="+", type=int, default=[8, 5, 1])
    lengths = parser.add_mutually_exclusive_group()
    lengths.add_argument("--lengths", nargs="+", type=int)
    lengths.add_argument("--prefix-lengths", nargs="+", type=int)
    lengths.add_argument("--image-lengths", nargs=3, type=int, action="append")
    parser.add_argument("--conflicts", type=int, default=50000)
    parser.add_argument("--solver", default="cadical195")
    parser.add_argument("--control", type=Path)
    parser.add_argument("--initial-period", type=int)
    args = parser.parse_args()
    if min(args.strides) < 1 or args.conflicts < 1:
        parser.error("use positive strides and conflict budget")
    unit = lcm(*args.strides)
    if args.prefix_lengths:
        cases = [(length,) for length in args.prefix_lengths]
        unit = 1
    else:
        cases = args.image_lengths or [(length,) * 3 for length in (args.lengths or [40, 80, 120])]
    if any(length < 2 or length % unit for case in cases for length in case):
        parser.error("lengths must be at least two and divisible by every stride")
    if args.control:
        images = args.control.read_text().split()
        if not check(images, (1, 5, 6)) or check([images[0]] * 3, (1, 5, 6)):
            raise AssertionError("Independent checker failed the published control")
    if args.initial_period is not None and args.initial_period < 1:
        parser.error("initial period must be positive")
    rows = []
    for case in cases:
        row = search(case, args.strides, args.conflicts, args.solver, args.initial_period)
        rows.append(row)
        print(f"lengths {tuple(case)}: {row['status']} ({row['stats']['conflicts']} conflicts)",
              file=sys.stderr, flush=True)
    print(json.dumps(dict(summary="Joint square-free SAT search",
                          strides=args.strides, conflicts=args.conflicts, results=rows)))


if __name__ == "__main__":
    main()
