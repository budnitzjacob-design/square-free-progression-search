"""Search ternary prefixes or substitutions satisfying several stride projections."""
import argparse
from itertools import accumulate, combinations, product
import json
from math import gcd, lcm
from pathlib import Path
import sys
from time import monotonic

from carrier import PhaseCarrier, carrier_factors, check_factor_control, synchronized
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
                          for index in range(offsets[image], offsets[image + 1]))[::stride]
        letters = None if images is None else "".join(images[i] for i in word)[::stride]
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


def check_phase_projection():
    # A length-five block read at stride three changes phase at its join.
    pairs = list(square_comparisons((5, 5), 3, ((0, 1),), 1))
    if pairs != [((0, 3),), ((3, 6),), ((6, 9),)]:
        raise AssertionError("Stride must be applied after concatenating the blocks")


def search(lengths, strides, conflicts, solver_name, initial_period=None, carrier=0, phase_model=None, export=None):
    from pysat.solvers import Solver

    def color(position, letter):
        return position * 3 + letter + 1

    offsets = tuple(accumulate((0, *lengths)))
    words = carrier_factors(5, carrier) if carrier else test_words(lengths)
    marker_slots = sum(lengths[0] // stride for stride in strides) if carrier else 0
    if phase_model:
        words = phase_model.words
        marker_slots = phase_model.marker_count()
    first_difference = 3 * offsets[-1] + marker_slots + 1
    difference = {}
    seen = set()
    square_witnesses = []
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

        def differs(first, second):
            pair = tuple(sorted((first, second)))
            if pair not in difference:
                variable = first_difference + len(difference)
                difference[pair] = variable
                for letter in range(3):
                    solver.add_clause([-variable, -color(first, letter),
                                       -color(second, letter)])
            return difference[pair]

        def forbid_equal(comparisons, stride=None):
            comparisons = tuple(comparisons)
            key = frozenset(differs(a, b) for a, b in comparisons if a != b)
            if key not in seen:
                seen.add(key)
                solver.add_clause(sorted(key))
                if export:
                    square_witnesses.append([stride, comparisons[0][0], len(comparisons)])

        def add_constraints(period_cap=None, images=None):
            for stride in strides:
                for comparisons in square_comparisons(lengths, stride, words, period_cap, images):
                    forbid_equal(comparisons, stride)

        def add_markers():
            variable = 3 * offsets[-1] + 1
            for stride in strides:
                markers = []
                for slot in range(0, lengths[0], stride):
                    markers.append(variable)
                    positions = [start + slot for start in offsets[:3]]
                    for a, b in combinations(positions, 2):
                        solver.add_clause([-variable, differs(a, b)])
                    for i, start in enumerate(offsets[3:-1], 3):
                        for letter in range(3):
                            solver.add_clause([-variable, -color(start + slot, letter),
                                               color(positions[i % 3], letter)])
                    variable += 1
                solver.add_clause(markers)

        def add_phase_markers():
            variable = 3 * offsets[-1] + 1
            for stride in strides:
                for phase in phase_model.markers(stride):
                    choices = []
                    for indices in phase:
                        choices.append(variable)
                        for a, b in combinations(indices, 2):
                            solver.add_clause([-variable, differs(a, b)])
                        variable += 1
                    solver.add_clause(choices)

        def add_sync_violations(images):
            for stride in strides:
                blocks = [image[::stride] for image in images]
                count = len(blocks[0])
                indices = [tuple(range(offsets[i], offsets[i + 1], stride)) for i in range(len(lengths))]
                for a, b in carrier_factors(2, carrier):
                    joined = blocks[a] + blocks[b]
                    join_indices = indices[a] + indices[b]
                    for shift in range(1, count):
                        factor = joined[shift:shift + count]
                        for image, block in enumerate(blocks):
                            if block == factor:
                                forbid_equal(zip(indices[image], join_indices[shift:shift + count]))

        def decode():
            positive = set(solver.get_model())
            return [
                "".join(str(next(letter for letter in range(3)
                                 if color(position, letter) in positive))
                        for position in range(offsets[image], offsets[image + 1]))
                for image in range(len(lengths))
            ]

        if carrier:
            add_markers()
        if phase_model:
            add_phase_markers()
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
            if phase_model:
                valid = phase_model.check(candidate)
            else:
                valid = synchronized(candidate, strides, carrier) if carrier else check(candidate, strides)
            if valid:
                status = True
                images = candidate
                break
            if initial_period is None:
                raise AssertionError("SAT assignment failed independent replay")
            previous = len(seen)
            add_constraints(images=candidate)
            if carrier:
                add_sync_violations(candidate)
            if phase_model:
                for stride in strides:
                    for comparisons in phase_model.synchronize_violations(candidate, stride):
                        forbid_equal(comparisons)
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
        if export and status is False:
            export.write_text(json.dumps(dict(size=lengths[0], strides=strides,
                pairs=list(difference), squares=square_witnesses)))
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
    parser.add_argument("--carrier", nargs="?", type=int, const=1, default=0, choices=(1, 2, 4))
    parser.add_argument("--phase-output", action="store_true",
                        help="Permit short blocks to cross stride phases")
    parser.add_argument("--lookahead", action="store_true",
                        help="Use a separate carrier image for each two-letter input factor")
    parser.add_argument("--export-obstruction", type=Path)
    args = parser.parse_args()
    if args.export_obstruction and (
        not args.prefix_lengths or len(args.prefix_lengths) != 1 or set(args.strides) != {1, 5, 8}
    ):
        parser.error("obstruction export requires one prefix length with strides 1, 5, and 8")
    if args.phase_output:
        check_phase_projection()
    if args.phase_output and (args.carrier or args.lookahead or not args.lengths or
                              args.initial_period is None):
        parser.error("phase-output requires --lengths and --initial-period and uses its own carrier")
    if args.lookahead and args.carrier:
        parser.error("choose either --carrier or --lookahead")
    if args.lookahead:
        args.carrier = -1
    types = 6 if args.lookahead else 3 * (args.carrier or 1)
    if min(args.strides) < 1 or args.conflicts < 1:
        parser.error("use positive strides and conflict budget")
    unit = lcm(*args.strides)
    if args.prefix_lengths:
        cases = [(length,) for length in args.prefix_lengths]
        unit = 1
    else:
        cases = args.image_lengths or [(length,) * types for length in (args.lengths or [40, 80, 120])]
    if any(length < 2 or (not args.phase_output and length % unit) for case in cases for length in case):
        parser.error("lengths must be at least two and divisible by every stride")
    if args.control:
        images = args.control.read_text().split()
        if not check(images, (1, 5, 6)) or check([images[0]] * 3, (1, 5, 6)):
            raise AssertionError("Independent checker failed the published control")
    if args.initial_period is not None and args.initial_period < 1:
        parser.error("initial period must be positive")
    if args.carrier and (args.initial_period is None or any(
        len(case) != types or len(set(case)) != 1 for case in cases
    )):
        parser.error("carrier mode uses uniform images and requires --initial-period")
    if args.carrier:
        check_factor_control()
        if args.control:
            if not synchronized(images * (types // 3), (1, 5, 6), args.carrier):
                raise AssertionError("Known positive images failed the carrier certificate")
            if synchronized([images[0]] * types, (1, 5, 6), args.carrier):
                raise AssertionError("Broken images passed the carrier certificate")
    rows = []
    for case in cases:
        phase_model = None
        if args.phase_output:
            phases = unit // gcd(unit, case[0])
            if phases not in (1, 2, 4, 8):
                parser.error("phase-output needs the least phase cycle size to be 1, 2, 4 or 8")
            phase_model = PhaseCarrier(case[0], phases, args.strides)
            case = (case[0],) * (3 * phases)
        row = search(case, args.strides, args.conflicts, args.solver, args.initial_period, args.carrier, phase_model, args.export_obstruction)
        rows.append(row)
        print(f"lengths {tuple(case)}: {row['status']} ({row['stats']['conflicts']} conflicts)",
              file=sys.stderr, flush=True)
    print(json.dumps(dict(summary="Joint square-free SAT search",
                          strides=args.strides, conflicts=args.conflicts, carrier=args.carrier, phase_output=args.phase_output, results=rows)))


if __name__ == "__main__":
    main()
