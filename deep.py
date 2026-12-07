"""Run the exact worker to a user-selected cutoff and node budget."""
import argparse
import json
from pathlib import Path
import subprocess
import tempfile

from pilot import square_free


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("length", type=int)
    parser.add_argument("nodes", type=int)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as directory:
        executable = Path(directory) / "search"
        subprocess.run(["c++", "-O3", "-std=c++17",
                        str(Path(__file__).with_name("search.cpp")),
                        "-o", str(executable)], check=True)
        result = json.loads(subprocess.check_output(
            [str(executable), "5", "8", str(args.length), str(args.length),
             str(args.nodes)], text=True))
    assert all(square_free(result["longest"][::stride]) for stride in (1, 5, 8))
    print(json.dumps(dict(result, summary="Exact prefix search with independent replay",
                          cutoff=args.length, budget=args.nodes)))


if __name__ == "__main__":
    main()
