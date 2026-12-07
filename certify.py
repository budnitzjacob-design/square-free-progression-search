"""Generate a standard binary LRAT proof for the reconstructed obstruction."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys


def main():
    output = Path(os.environ["RESEARCH_ARTIFACT_DIR"])
    formula = output / "obstruction.cnf"
    proof = output / "obstruction.lrat"
    subprocess.run([sys.executable, str(Path(__file__).with_name("obstruction_cnf.py")),
                    sys.argv[1], str(formula)], check=True)
    lean = Path(subprocess.check_output(["lean", "--print-prefix"], text=True).strip())
    result = subprocess.run([str(lean / "bin" / "cadical"), "--lrat", "--binary",
                             "--checkproof=2", str(formula), str(proof)],
                            stdout=sys.stderr, check=False)
    if result.returncode != 20 or not proof.exists():
        raise SystemExit(f"Expected CaDiCaL UNSAT with proof, got {result.returncode}")
    print(json.dumps(dict(summary="Generated a binary LRAT refutation",
                          files={path.name: {"bytes": path.stat().st_size,
                                             "sha256": hashlib.file_digest(path.open("rb"), "sha256").hexdigest()}
                                 for path in (formula, proof)})))


if __name__ == "__main__":
    main()
