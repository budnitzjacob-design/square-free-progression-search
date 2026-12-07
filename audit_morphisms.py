"""Screen actual morphisms from the authors' Table 1 at every starting phase."""
import argparse
import json
from pathlib import Path


def violating_ends(word, cap):
    """Earliest known square endpoint for each start or any later start."""
    size = len(word)
    first_end = [size + 1] * (size + 1)
    for period in range(1, min(cap, size // 2) + 1):
        for start in range(size - 2 * period + 1):
            middle = start + period
            end = middle + period
            if end < first_end[start] and word[start:middle] == word[middle:end]:
                first_end[start] = end
    for start in range(size - 1, -1, -1):
        first_end[start] = min(first_end[start], first_end[start + 1])
    return first_end


def table_rows(path):
    for entry in path.read_text().strip().split("\n\n"):
        label, *images = entry.splitlines()
        if len(images) != 3:
            raise ValueError(f"Expected three images for {label}")
        yield label, images


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("table", type=Path)
    parser.add_argument("--span", type=int, default=4096)
    parser.add_argument("--period", type=int, default=40)
    args = parser.parse_args()
    binary = [i.bit_count() % 2 for i in range(args.span + 1)]
    source = [b - a + 1 for a, b in zip(binary, binary[1:])]
    rows = []
    for label, images in table_rows(args.table):
        word = "".join(images[c] for c in source[:args.span // min(map(len, images)) + 1])
        word = word[:args.span]
        strides = (5, 8)
        ends = {d: [violating_ends(word[r::d], args.period) for r in range(d)] for d in strides}
        best = (0, 0)
        for start in range(len(word)):
            span = len(word) - start
            for stride in strides:
                r = start % stride
                projected = word[r::stride]
                end = ends[stride][r][start // stride]
                if end <= len(projected):
                    span = min(span, r + stride * (end - 1) - start)
            best = max(best, (span, start))
        rows.append(dict(source_pair=label, surviving_span_upper_bound=best[0],
                         offset=best[1], sample_length=len(word)))
    rows.sort(key=lambda row: -row["surviving_span_upper_bound"])
    print(json.dumps(dict(summary="Published morphisms screened for short projected squares",
                          period_cap=args.period, rows=rows)))


if __name__ == "__main__":
    main()
