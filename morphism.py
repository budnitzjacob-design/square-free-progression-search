"""Test cyclic ternary uniform morphisms seeded by an archived prefix.

For uniform morphisms the length-three test is the criterion used by the
authors' table_1_blue.cpp. Report finite test outcomes, not a formal theorem.
"""
import argparse
from itertools import product
import json
from math import lcm
from pathlib import Path

from pilot import square_free


TRIPLES = tuple(word for word in product(range(3), repeat=3)
                if word[0] != word[1] and word[1] != word[2])


def valid(seed, stride):
    projected = seed[::stride]
    images = [tuple((int(letter) + shift) % 3 for letter in projected)
              for shift in range(3)]
    return all(square_free(images[a] + images[b] + images[c]) for a, b, c in TRIPLES)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path, help="search result JSON containing longest")
    parser.add_argument("p", type=int)
    parser.add_argument("q", type=int)
    parser.add_argument("max_multiple", type=int)
    args = parser.parse_args()
    word = json.loads(args.input.read_text())["longest"]
    unit = lcm(args.p, args.q)
    rows = []
    for multiple in range(1, args.max_multiple + 1):
        length = multiple * unit
        candidates = {word[start:start + length]
                      for start in range(0, len(word) - length + 1, unit)}
        survivors = candidates
        passed = {}
        for stride in (args.q, args.p, 1):
            survivors = {seed for seed in survivors if valid(seed, stride)}
            passed[stride] = len(survivors)
        rows.append(dict(length=length, candidates=len(candidates), passed=passed,
                         accepted=sorted(survivors)))
    print(json.dumps({"summary": "Cyclic uniform morphisms screened",
                      "p": args.p, "q": args.q, "results": rows}))


if __name__ == "__main__":
    main()
