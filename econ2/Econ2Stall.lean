/-!
# ECON-2: the stall theorem

Machine-checked companion to experiment ECON-2 of the mini-world (minimir) project,
https://minimir.ilinmaks.com/econ2.html, program `econ2/econ2.py` (protocol ECON2-v1).

Model (as in `econ2.py`). Resident `i` has a reserve `R i` and a saturation level `T i`.
Each day a resident who wants a service buys it at price 1 only if the reserve remains
(`w i - 1 ≥ R i`); a resident who does not want a service agrees to provide one only if
`w i < T i`. Eligibility is evaluated on the balances at the start of the day. At the end
of the day a levy of `rate` is taken from the amount above the threshold `θ`, then every
balance below the guaranteed minimum is topped up to it.

Result. If the levy threshold is not below any resident's saturation level and on some day
every resident holds at least their saturation level, then no deal happens on that day or on
any later day. In particular, with saturation levels at most 15, a threshold of 15 or more
and a start of 40 units per resident, the number of deals is zero on every day.

Checked with Lean 4.31.0, core library only (no Mathlib), no `sorry`, no extra axioms.
-/

namespace Econ2

/-- Daily levy. Code: `lv = rate * max(w - theta, 0); w -= lv`. -/
def levy (rate θ w : Rat) : Rat := if θ < w then w - rate * (w - θ) else w

/-- Top-up to the guaranteed minimum (`none`: the rule is absent).
Code: `w += max(floor - w, 0)`. -/
def topUp (floor : Option Rat) (w : Rat) : Rat :=
  match floor with
  | none => w
  | some f => if w < f then f else w

/-- End-of-day rule: levy first, then top-up, as in the code. -/
def endOfDay (rate θ : Rat) (floor : Option Rat) (w : Rat) : Rat :=
  topUp floor (levy rate θ w)

/-- Parameters of a world with `n` residents. -/
structure Params (n : Nat) where
  R : Fin n → Rat
  T : Fin n → Rat
  rate : Rat
  θ : Rat
  floor : Option Rat

/-- A deal: `buyer` pays 1 to `seller`. -/
structure Deal (n : Nat) where
  buyer : Fin n
  seller : Fin n

/-- A deal is admissible on a day with wishes `want` and start-of-day balances `w`.
Code: `buyers = want & (w - 1 >= R)`, `sellers = ~want & (w < T)`. -/
def Valid {n : Nat} (p : Params n) (want : Fin n → Bool) (w : Fin n → Rat) (d : Deal n) : Prop :=
  want d.buyer = true ∧ p.R d.buyer ≤ w d.buyer - 1 ∧
  want d.seller = false ∧ w d.seller < p.T d.seller

/-- Balances after a list of deals. -/
def afterDeals {n : Nat} (w : Fin n → Rat) : List (Deal n) → Fin n → Rat
  | [] => w
  | d :: ds => fun i =>
      afterDeals w ds i - (if d.buyer = i then 1 else 0) + (if d.seller = i then 1 else 0)

/-- One day of the world: from balances `w` to balances `w'` with `k` deals.
The code picks `k = min (#buyers) (#sellers)` pairs from random permutations; here any list of
admissible deals is allowed, which covers the code as a special case. -/
def Step {n : Nat} (p : Params n) (w w' : Fin n → Rat) (k : Nat) : Prop :=
  ∃ (want : Fin n → Bool) (deals : List (Deal n)),
    (∀ d ∈ deals, Valid p want w d) ∧ deals.length = k ∧
    ∀ i, w' i = endOfDay p.rate p.θ p.floor (afterDeals w deals i)

/-- Every resident holds at least their saturation level. -/
def Saturated {n : Nat} (p : Params n) (w : Fin n → Rat) : Prop := ∀ i, p.T i ≤ w i

theorem levy_ge {rate θ T w : Rat} (h1 : rate ≤ 1) (hθ : T ≤ θ) (hw : T ≤ w) :
    T ≤ levy rate θ w := by
  unfold levy
  split
  · next h =>
    have : rate * (w - θ) ≤ 1 * (w - θ) := Rat.mul_le_mul_of_nonneg_right h1 (by grind)
    grind
  · exact hw

theorem topUp_ge {T w : Rat} (floor : Option Rat) (hw : T ≤ w) : T ≤ topUp floor w := by
  unfold topUp
  split
  · exact hw
  · split <;> grind

theorem endOfDay_ge {rate θ T w : Rat} (floor : Option Rat) (h1 : rate ≤ 1) (hθ : T ≤ θ)
    (hw : T ≤ w) : T ≤ endOfDay rate θ floor w :=
  topUp_ge floor (levy_ge h1 hθ hw)

/-- In a saturated world no deal is admissible, so a day has no deals. -/
theorem deals_nil_of_saturated {n : Nat} {p : Params n} {want : Fin n → Bool}
    {w : Fin n → Rat} (hs : Saturated p w) {deals : List (Deal n)}
    (hv : ∀ d ∈ deals, Valid p want w d) : deals = [] := by
  cases deals with
  | nil => rfl
  | cons d ds =>
    have h := (hv d (by simp)).2.2.2
    have := hs d.seller
    grind

/-- One day in a saturated world: zero deals, and the world stays saturated. -/
theorem step_of_saturated {n : Nat} {p : Params n} {w w' : Fin n → Rat} {k : Nat}
    (h1 : p.rate ≤ 1) (hθ : ∀ i, p.T i ≤ p.θ) (hs : Saturated p w) (hstep : Step p w w' k) :
    k = 0 ∧ Saturated p w' := by
  obtain ⟨want, deals, hv, hk, hnext⟩ := hstep
  have hnil := deals_nil_of_saturated hs hv
  subst hnil
  refine ⟨by simpa using hk.symm, ?_⟩
  intro i
  rw [hnext i]
  exact endOfDay_ge p.floor h1 (hθ i) (hs i)

/-- **Stall theorem.** Along any trajectory of the world, if the threshold is not below any
saturation level and the world is saturated on day 0, then there are no deals on any day. -/
theorem stall {n : Nat} (p : Params n) (w : Nat → Fin n → Rat) (k : Nat → Nat)
    (h1 : p.rate ≤ 1) (hθ : ∀ i, p.T i ≤ p.θ)
    (hrun : ∀ t, Step p (w t) (w (t + 1)) (k t)) (h0 : Saturated p (w 0)) :
    ∀ t, k t = 0 ∧ Saturated p (w t) := by
  have hsat : ∀ t, Saturated p (w t) := by
    intro t
    induction t with
    | zero => exact h0
    | succ t ih => exact (step_of_saturated h1 hθ ih (hrun t)).2
  intro t
  exact ⟨(step_of_saturated h1 hθ (hsat t) (hrun t)).1, hsat t⟩

/-- **ECON-2, start of 40.** In the experiment saturation levels are at most 15
(`T = R + G`, `R ≤ 5`, `G ≤ 10`) and the levy rate is 1/10. With a threshold of 15 or more
and a start of 40 units per resident, the number of deals is zero on every day, for any
guaranteed minimum (or none). These are the conditions of every cell of the ECON-2 table
that shows 0.00 from the start of 40 with both rules. -/
theorem econ2_start40_no_deals {n : Nat} (p : Params n) (w : Nat → Fin n → Rat) (k : Nat → Nat)
    (hrate : p.rate = 1 / 10) (hT : ∀ i, p.T i ≤ 15) (hθ : 15 ≤ p.θ)
    (hstart : ∀ i, w 0 i = 40)
    (hrun : ∀ t, Step p (w t) (w (t + 1)) (k t)) :
    ∀ t, k t = 0 := by
  intro t
  have h1 : p.rate ≤ 1 := by rw [hrate]; grind
  have hθ' : ∀ i, p.T i ≤ p.θ := fun i => Rat.le_trans (hT i) hθ
  have h0 : Saturated p (w 0) := by
    intro i
    rw [hstart i]
    have := hT i
    grind
  exact (stall p w k h1 hθ' hrun h0 t).1

end Econ2

#print axioms Econ2.stall
#print axioms Econ2.econ2_start40_no_deals
