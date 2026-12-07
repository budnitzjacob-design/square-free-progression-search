"""Reconstruct an obstruction CNF from its positional witnesses."""
import argparse
import json
from itertools import combinations
from pathlib import Path


def cnf(data):
    size = data["size"]
    pairs = [tuple(pair) for pair in data["pairs"]]
    identifiers = {pair: 3 * size + index + 1 for index, pair in enumerate(pairs)}
    if len(identifiers) != len(pairs):
        raise ValueError("Repeated pair")
    for i in range(size):
        letters = [3 * i + k + 1 for k in range(3)]
        yield letters
        yield from ([-a, -b] for a, b in combinations(letters, 2))
    yield [1]
    yield [5]
    for (a, b), variable in identifiers.items():
        if not 0 <= a < b < size:
            raise ValueError("Invalid pair")
        for k in range(3):
            yield [-variable, -(3 * a + k + 1), -(3 * b + k + 1)]
    for stride, start, period in data["squares"]:
        if (stride not in (1, 5, 8) or start < 0 or start % stride
                or period < 1 or start + stride * (2 * period - 1) >= size):
            raise ValueError("Invalid square")
        yield sorted({identifiers[(start + stride * j, start + stride * (period + j))]
                      for j in range(period)})


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("manifest", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    data = json.loads(args.manifest.read_text())
    clauses = list(cnf(data))
    with args.output.open("w") as stream:
        print("p cnf", 3 * data["size"] + len(data["pairs"]), len(clauses), file=stream)
        for clause in clauses:
            print(*clause, 0, file=stream)


if __name__ == "__main__":
    main()
