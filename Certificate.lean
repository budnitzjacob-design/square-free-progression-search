import Obstruction
import Std.Tactic.BVDecide.LRAT.Checker
import Std.Tactic.BVDecide.LRAT.Parser

namespace SquareFreeProgressions
open Std.Sat

structure SquareRow where
  stride : Nat
  start : Nat
  period : Nat
  ids : List Nat
  deriving Lean.FromJson, Inhabited

structure InstanceData where
  size : Nat
  pairs : Array (Nat × Nat)
  squares : List SquareRow
  deriving Lean.FromJson

def color (position letter : Nat) : Nat := 3 * position + letter + 1

def difference (data : InstanceData) (index : Nat) : Nat := 3 * data.size + index + 1

def assignment (data : InstanceData) (word : Nat → Fin 3) (id : Nat) : Bool :=
  if id ≤ 3 * data.size then
    decide ((word ((id - 1) / 3)).val = (id - 1) % 3)
  else
    let (a, b) := data.pairs[id - 3 * data.size - 1]!
    decide (word a ≠ word b)

def colorClauses (i : Nat) : List (List (Nat × Bool)) :=
  let a := color i 0
  let b := color i 1
  let c := color i 2
  [[(a,true),(b,true),(c,true)], [(a,false),(b,false)],
    [(a,false),(c,false)], [(b,false),(c,false)]]

def differenceClauses (data : InstanceData) (i : Nat) : List (List (Nat × Bool)) :=
  let (a,b) := data.pairs[i]!
  (List.range 3).map fun k => [(difference data i,false),(color a k,false),(color b k,false)]

def squareClause (row : SquareRow) : List (Nat × Bool) :=
  row.ids.mergeSort.map (fun id => (id,true))

def formula (data : InstanceData) : CNF Nat :=
  ⟨(((List.range data.size).flatMap colorClauses
      ++ [[(1,true)],[(5,true)]]
      ++ (List.range data.pairs.size).flatMap (differenceClauses data)
      ++ data.squares.map squareClause).map CNF.Clause.ofLiterals).toArray⟩

def validRow (data : InstanceData) (row : SquareRow) : Prop :=
  row.stride ∈ [1,5,8] ∧ 0 < row.period ∧ row.ids.length = row.period ∧
    ∀ j ∈ List.range row.period,
      let id := row.ids[j]!
      3 * data.size < id ∧
      data.pairs[id - 3 * data.size - 1]! =
        (row.stride * (row.start + j), row.stride * (row.start + row.period + j))

def semanticCheck (data : InstanceData) : Bool :=
  decide (2 ≤ data.size) &&
  data.pairs.all (fun p => decide (p.1 < data.size ∧ p.2 < data.size)) &&
  data.squares.all fun row =>
    decide (row.stride ∈ [1,5,8] ∧ 0 < row.period ∧ row.ids.length = row.period) &&
      (List.range row.period).all fun j =>
        let id := row.ids[j]!
        decide (3 * data.size < id ∧
          data.pairs[id - 3 * data.size - 1]! =
            (row.stride * (row.start + j), row.stride * (row.start + row.period + j)))

private theorem assignment_color {data : InstanceData} {word : Nat → Fin 3}
    {i k : Nat} (hi : i < data.size) (hk : k < 3) :
    assignment data word (color i k) = decide ((word i).val = k) := by
  have h₁ : color i k ≤ 3 * data.size := by unfold color; omega
  have h₂ : (color i k - 1) / 3 = i := by unfold color; omega
  have h₃ : (color i k - 1) % 3 = k := by unfold color; omega
  simp [assignment, h₁, h₂, h₃]

private theorem assignment_diff (data : InstanceData) (word : Nat → Fin 3) (i : Nat) :
    assignment data word (difference data i) = decide
      (word data.pairs[i]!.1 ≠ word data.pairs[i]!.2) := by
  have h₁ : ¬ difference data i ≤ 3 * data.size := by unfold difference; omega
  have h₂ : difference data i - 3 * data.size - 1 = i := by unfold difference; omega
  simp [assignment, h₁, h₂]

private theorem satisfied_of_literal {a : Nat → Bool} {clause : List (Nat × Bool)}
    {id : Nat} {pol : Bool} (mem : (id,pol) ∈ clause) (value : a id = pol) :
    (CNF.Clause.ofLiterals clause).eval a = true := by
  simp only [CNF.Clause.eval, CNF.Clause.literals_ofLiterals, List.any_eq_true]
  exact ⟨(id,pol), mem, by simp [value]⟩

theorem semantic_sound (data : InstanceData) (ok : semanticCheck data = true)
    (word : Nat → Fin 3) (valid : InfiniteSolution word)
    (first : word 0 = 0) (second : word 1 = 1) :
    (formula data).eval (assignment data word) = true := by
  simp only [semanticCheck, Bool.and_eq_true, decide_eq_true_eq, Array.all_eq_true,
    List.all_eq_true, List.mem_range] at ok
  rcases ok with ⟨⟨size, pairs⟩, squares⟩
  simp only [formula, CNF.eval, List.all_toArray, List.all_eq_true, List.mem_map,
    List.mem_append, List.mem_flatMap, List.mem_range]
  intro c hc
  obtain ⟨clause, membership, rfl⟩ := hc
  rcases membership with ((colors | units) | differences) | square
  · obtain ⟨i, hi, member⟩ := colors
    have ha := assignment_color (word := word) hi (k := 0) (by decide)
    have hb := assignment_color (word := word) hi (k := 1) (by decide)
    have hc := assignment_color (word := word) hi (k := 2) (by decide)
    have hval := (word i).isLt
    have range : (word i).val = 0 ∨ (word i).val = 1 ∨ (word i).val = 2 := by omega
    simp [colorClauses] at member
    rcases member with rfl | rfl | rfl | rfl <;>
      simp [CNF.Clause.eval, CNF.Clause.literals_ofLiterals, ha, hb, hc] <;> omega
  · simp at units
    rcases units with rfl | rfl
    · apply satisfied_of_literal (id := 1) (pol := true) (by simp)
      change assignment data word (color 0 0) = true
      rw [assignment_color (by omega) (by decide)]
      simp [first]
    · apply satisfied_of_literal (id := 5) (pol := true) (by simp)
      change assignment data word (color 1 1) = true
      rw [assignment_color (by omega) (by decide)]
      simp [second]
  · obtain ⟨i, hi, member⟩ := differences
    simp [differenceClauses, List.mem_map, List.mem_range] at member
    obtain ⟨k, hk, rfl⟩ := member
    have bounds : data.pairs[i]!.1 < data.size ∧ data.pairs[i]!.2 < data.size := by
      simpa only [getElem!_pos data.pairs i hi] using pairs i hi
    have h₁ := assignment_color (word := word) bounds.1 hk
    have h₂ := assignment_color (word := word) bounds.2 hk
    have h₃ := assignment_diff data word i
    simp [CNF.Clause.eval, CNF.Clause.literals_ofLiterals, h₁, h₂, h₃, Fin.ext_iff] <;> omega
  · obtain ⟨row, mem, rfl⟩ := square
    have ⟨⟨stride, positive, length⟩, rows⟩ := squares row mem
    obtain ⟨j, different⟩ := valid row.stride stride row.start row.period positive
    let id := row.ids[j.val]!
    have ⟨large, pair⟩ := rows j.val j.isLt
    have hmem : id ∈ row.ids := by
      dsimp [id]
      rw [getElem!_pos _ _ (by simp [length, j.isLt])]
      exact List.getElem_mem _
    have value : assignment data word id = true := by
      unfold assignment
      rw [ite_eq_right (show ¬ id ≤ 3 * data.size by exact Nat.not_le_of_lt large)]
      change decide (word data.pairs[row.ids[j.val]! - 3 * data.size - 1]!.1 ≠
        word data.pairs[row.ids[j.val]! - 3 * data.size - 1]!.2) = true
      rw [pair]
      simp [different]
    apply satisfied_of_literal (id := id) (pol := true) _ value
    simp [squareClause, hmem]

def shiftAction : Std.Tactic.BVDecide.LRAT.IntAction →
    Std.Tactic.BVDecide.LRAT.IntAction
  | .addRup id c r => .addRup id (c.map shiftLiteral) r
  | .addRat id c (pivot, polarity) r rat =>
    .addRat id (c.map shiftLiteral) (pivot + 1, polarity) r rat
  | .addEmpty id r => .addEmpty id r
  | .del ids => .del ids
where
  shiftLiteral (literal : Int) : Int :=
    if literal > 0 then literal + 1 else literal - 1

theorem solved_of_certified (data : InstanceData) (semantics : semanticCheck data = true)
    (proof : Array Std.Tactic.BVDecide.LRAT.IntAction)
    (certificate : Std.Tactic.BVDecide.LRAT.check proof (formula data) = true) :
    ¬ ∃ word : Nat → Fin 3, InfiniteSolution word := by
  rintro ⟨word, good⟩
  obtain ⟨normal, valid, first, second⟩ := normalizeSolution good
  have impossible := Std.Tactic.BVDecide.LRAT.check_sound proof (formula data) certificate
    (assignment data normal)
  rw [semantic_sound data semantics normal valid first second] at impossible
  exact Bool.noConfusion impossible

end SquareFreeProgressions
