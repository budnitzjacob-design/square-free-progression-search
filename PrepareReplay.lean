import Certificate
import Lean.Meta.Tactic.BVDecide.LRAT.Trim

open SquareFreeProgressions

def main (args : List String) : IO Unit := do
  let [proofPath, outputPath] := args | throw (IO.userError "Usage: PrepareReplay proof.lrat output.txt")
  let proof ← Std.Tactic.BVDecide.LRAT.loadLRATProof proofPath
  let proof ← IO.ofExcept (Lean.Meta.Tactic.BVDecide.LRAT.trim proof)
  IO.FS.writeFile outputPath (Std.Tactic.BVDecide.LRAT.lratProofToString (proof.map shiftAction))
