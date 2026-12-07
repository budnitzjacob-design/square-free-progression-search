#!/bin/sh
set -eu
cd "$(dirname "$0")"
root="$(pwd)"
export LEAN_PATH="$root:$(lean --print-prefix)/lib/lean"
lean -o Obstruction.olean "$root/Obstruction.lean"
lean -o Certificate.olean "$root/Certificate.lean"
lean "$root/Solved.lean"
