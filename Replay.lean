import Certificate
import Lean.Meta.Tactic.BVDecide.LRAT.Trim

open SquareFreeProgressions

def main (args : List String) : IO Unit := do
  let [instancePath, proofPath] := args | throw (IO.userError "Usage: Replay instance.json proof.lrat")
  let data ← IO.ofExcept (Lean.Json.parse (← IO.FS.readFile instancePath) >>= Lean.fromJson?)
  unless semanticCheck data do throw (IO.userError "Rejected the instance semantics")
  let proof ← Std.Tactic.BVDecide.LRAT.loadLRATProof proofPath
  let proof ← IO.ofExcept (Lean.Meta.Tactic.BVDecide.LRAT.trim proof)
  unless Std.Tactic.BVDecide.LRAT.check (proof.map shiftAction) (formula data) do
    throw (IO.userError "Rejected the LRAT certificate")
  IO.println "{\"summary\":\"Lean verified the LRAT proof and positional encoding checks\"}"
