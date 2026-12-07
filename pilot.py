"""Compile the local worker, check published controls and run the target."""
import json
from pathlib import Path
import subprocess
import tempfile


def square_free(word):
    return all(
        word[start:start + period] != word[start + period:start + 2 * period]
        for period in range(1, len(word) // 2 + 1)
        for start in range(len(word) - 2 * period + 1)
    )


def main():
    cases = [(3, 4, 128, 128, 1000000), (5, 6, 128, 128, 10000000),
             (5, 8, 512, 512, 100000000)]
    with tempfile.TemporaryDirectory() as directory:
        executable = Path(directory) / "search"
        source = Path(__file__).with_name("search.cpp")
        subprocess.run(["c++", "-O3", "-std=c++17", "-Wall", "-Wextra",
                        str(source), "-o", str(executable)], check=True)
        results = []
        for p, q, length, period, budget in cases:
            output = subprocess.check_output(
                [str(executable), *map(str, (p, q, length, period, budget))],
                text=True,
            )
            result = json.loads(output)
            word = result["longest"]
            assert all(square_free(word[::stride]) for stride in (1, p, q))
            results.append(dict(result, p=p, q=q, cutoff=length,
                                period_cap=period, budget=budget))
    assert results[0]["status"] == "exhausted"
    assert results[1]["status"] == "prefix_found"
    print(json.dumps({"summary": "Published controls passed and target prefix checked.",
                      "results": results}))


if __name__ == "__main__":
    main()
