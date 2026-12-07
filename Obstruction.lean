import Lean

namespace SquareFreeProgressions

def SquareFree (word : Nat → Fin 3) : Prop :=
  ∀ start period : Nat, 0 < period →
    ∃ j : Fin period, word (start + j) ≠ word (start + period + j)

def InfiniteSolution (word : Nat → Fin 3) : Prop :=
  ∀ stride ∈ [1, 5, 8], SquareFree (fun k => word (stride * k))

/-- An obstruction can be stated using a finite word and only squares fully inside it. -/
def ValidPrefix (size : Nat) (word : Fin size → Fin 3) : Prop :=
  ∀ stride ∈ [1, 5, 8], ∀ start period : Nat, 0 < period →
    ∀ bound : stride * (start + 2 * period - 1) < size,
      ∃ j : Fin period,
        word ⟨stride * (start + j), Nat.lt_of_le_of_lt
          (Nat.mul_le_mul_left stride (by have := j.isLt; omega)) bound⟩ ≠
        word ⟨stride * (start + period + j), Nat.lt_of_le_of_lt
          (Nat.mul_le_mul_left stride (by have := j.isLt; omega)) bound⟩

theorem infiniteSolution_prefix {word : Nat → Fin 3} (valid : InfiniteSolution word)
    (size : Nat) : ValidPrefix size (fun i => word i) := by
  intro stride hstride start period hperiod bound
  obtain ⟨j, different⟩ := valid stride hstride start period hperiod
  exact ⟨j, different⟩

theorem noInfiniteSolution_of_obstruction (size : Nat)
    (obstruction : ∀ word : Fin size → Fin 3, ¬ ValidPrefix size word) :
    ¬ ∃ word : Nat → Fin 3, InfiniteSolution word := by
  rintro ⟨word, valid⟩
  exact obstruction _ (infiniteSolution_prefix valid size)

def normalizeLetter (a b x : Fin 3) : Fin 3 :=
  if x = a then 0 else if x = b then 1 else 2

theorem normalizeLetter_injective {a b : Fin 3} (different : a ≠ b)
    {x y : Fin 3} (equal : normalizeLetter a b x = normalizeLetter a b y) : x = y := by
  have ha := a.isLt
  have hb := b.isLt
  have hx := x.isLt
  have hy := y.isLt
  unfold normalizeLetter at equal
  repeat' split at equal
  all_goals simp_all [Fin.ext_iff] <;> omega

theorem normalizeSolution {word : Nat → Fin 3} (valid : InfiniteSolution word) :
    ∃ normal : Nat → Fin 3, InfiniteSolution normal ∧ normal 0 = 0 ∧ normal 1 = 1 := by
  obtain ⟨j, different⟩ := valid 1 (by simp) 0 1 (by decide)
  have hj : j.val = 0 := by have := j.isLt; omega
  have diff : word 0 ≠ word 1 := by simpa [hj] using different
  refine ⟨fun n => normalizeLetter (word 0) (word 1) (word n), ?_, ?_, ?_⟩
  · intro stride hs start period hp
    obtain ⟨k, hk⟩ := valid stride hs start period hp
    exact ⟨k, fun equal => hk (normalizeLetter_injective diff equal)⟩
  · simp [normalizeLetter]
  · simp [normalizeLetter, Ne.symm diff]

#print axioms noInfiniteSolution_of_obstruction
end SquareFreeProgressions
