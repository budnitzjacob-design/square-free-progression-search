import Certificate

namespace SquareFreeProgressions

def archivedInstance : InstanceData :=
  ((Lean.Json.parse (include_str "instance.json")) >>= Lean.fromJson?).toOption.getD
    ⟨0, #[], []⟩

def archivedProof : Array Std.Tactic.BVDecide.LRAT.IntAction :=
  (Std.Tactic.BVDecide.LRAT.parseLRATProof
    (include_str "replay.lrat.txt").toUTF8).toOption.getD #[]

set_option maxRecDepth 1000000 in
set_option maxHeartbeats 0 in
theorem archivedSemantics : semanticCheck archivedInstance = true := by native_decide

set_option maxRecDepth 1000000 in
set_option maxHeartbeats 0 in
theorem archivedRefutation :
    Std.Tactic.BVDecide.LRAT.check archivedProof (formula archivedInstance) = true := by
  native_decide

theorem squareFreeFiveEight : ¬ ∃ word : Nat → Fin 3, InfiniteSolution word :=
  solved_of_certified archivedInstance archivedSemantics archivedProof archivedRefutation

#check squareFreeFiveEight
#print axioms squareFreeFiveEight

end SquareFreeProgressions
