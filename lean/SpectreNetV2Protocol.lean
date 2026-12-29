/-
  SpectreNetV2Protocol.lean — Pure-Init Lean 4.37.1 Formalization of SpectreNet v2 Invariants.
  Zero sorry, zero admit, zero native_decide, standard axioms only.

  Formalizes:
  1. Verifier-gated claim acceptance soundness (no unverified, sorry, disallowed-axiom, or
     Peanut-falsified claim is ever accepted).
  2. Strict sequence-number monotonicity and idempotent replay.
  3. Figure-8 Throat Link algebraic invariants:
     - Twist phase correction R_z(-2*phi) o R_z(2*phi) = id
     - Pauli Bell-measurement correction involution sigma_m^2 = id
     - Counter-circulating lobes cancel common-mode noise and double differential signal
  4. Relativistic latency lower bound (total >= d/c) and Zero-Added-Latency iff theorem
     (added_latency = 0 <-> all 6 overhead terms = 0).
-/

namespace SpectreNetV2

-- ============================================================
-- 1. Verifier-Gated Acceptance Soundness
-- ============================================================

inductive AxiomKind where
  | propext
  | classicalChoice
  | quotSound
  | other
  deriving DecidableEq, Repr

def isAllowedAxiom : AxiomKind → Bool
  | .propext         => true
  | .classicalChoice => true
  | .quotSound       => true
  | .other           => false

def allAllowed : List AxiomKind → Bool
  | []      => true
  | a :: as => isAllowedAxiom a && allAllowed as

structure Receipt where
  claimHash       : Nat
  verdictAccepted : Bool
  sorryCount      : Nat
  axioms          : List AxiomKind
  deriving DecidableEq, Repr

def receiptValid (expectedHash : Nat) (r : Receipt) : Bool :=
  (r.claimHash == expectedHash) &&
  r.verdictAccepted &&
  (r.sorryCount == 0) &&
  allAllowed r.axioms

structure ProtocolState where
  accepted  : List Nat
  falsified : List Nat
  deriving DecidableEq, Repr

def acceptClaim (st : ProtocolState) (claimHash : Nat) (r : Receipt) : ProtocolState :=
  if receiptValid claimHash r && !(claimHash ∈ st.falsified) then
    if claimHash ∈ st.accepted then st
    else { st with accepted := claimHash :: st.accepted }
  else st

theorem allAllowed_false_of_other_mem :
    ∀ (xs : List AxiomKind), AxiomKind.other ∈ xs → allAllowed xs = false
  | [], h => nomatch h
  | a :: as, h => by
    simp only [List.mem_cons] at h
    rcases h with rfl | hmem
    · simp [allAllowed, isAllowedAxiom]
    · simp [allAllowed, allAllowed_false_of_other_mem as hmem]

theorem sorry_never_accepted (st : ProtocolState) (h : Nat) (r : Receipt)
    (hs : r.sorryCount > 0) :
    acceptClaim st h r = st := by
  have hzero : (r.sorryCount == 0) = false := by
    cases hsc : r.sorryCount with
    | zero => omega
    | succ _ => rfl
  simp [acceptClaim, receiptValid, hzero]

theorem disallowed_axiom_never_accepted (st : ProtocolState) (h : Nat) (r : Receipt)
    (ha : AxiomKind.other ∈ r.axioms) :
    acceptClaim st h r = st := by
  have hfalse : allAllowed r.axioms = false := allAllowed_false_of_other_mem r.axioms ha
  simp [acceptClaim, receiptValid, hfalse]

theorem falsified_claim_not_accepted (st : ProtocolState) (h : Nat) (r : Receipt)
    (hf : h ∈ st.falsified) :
    acceptClaim st h r = st := by
  simp [acceptClaim, hf]

theorem accepted_implies_verified (st : ProtocolState) (h : Nat) (r : Receipt)
    (hnot : h ∉ st.accepted)
    (hacc : h ∈ (acceptClaim st h r).accepted) :
    receiptValid h r = true ∧ h ∉ st.falsified := by
  unfold acceptClaim at hacc
  by_cases hcond : (receiptValid h r && !(decide (h ∈ st.falsified))) = true
  · simp [hcond] at hacc
    simp [Bool.and_eq_true] at hcond
    exact ⟨hcond.1, hcond.2⟩
  · simp [hcond] at hacc
    exact absurd hacc hnot

-- ============================================================
-- 2. Monotone Sequence Numbers & Idempotent Replay
-- ============================================================

structure SeqState where
  lastSeq   : Nat
  processed : List (Nat × Nat)
  deriving DecidableEq, Repr

def stepSeq (st : SeqState) (seq msgId : Nat) : SeqState :=
  if st.lastSeq < seq then
    { lastSeq := seq, processed := (seq, msgId) :: st.processed }
  else
    st

theorem seq_monotone (st : SeqState) (seq msgId : Nat) :
    st.lastSeq ≤ (stepSeq st seq msgId).lastSeq := by
  unfold stepSeq
  split
  · dsimp; omega
  · exact Nat.le_refl _

theorem fresh_seq_strictly_increases (st : SeqState) (seq msgId : Nat)
    (hlt : st.lastSeq < seq) :
    (stepSeq st seq msgId).lastSeq = seq ∧ st.lastSeq < (stepSeq st seq msgId).lastSeq := by
  simp [stepSeq, hlt]

theorem replay_idempotent (st : SeqState) (seq msgId : Nat)
    (hle : seq ≤ st.lastSeq) :
    stepSeq st seq msgId = st := by
  have hnot : ¬ (st.lastSeq < seq) := by omega
  simp [stepSeq, hnot]

-- ============================================================
-- 3. Figure-8 Throat Link Algebraic Invariants
-- ============================================================

def applyTwist (theta phi : Int) : Int := theta + 2 * phi
def correctTwist (theta phi : Int) : Int := theta - 2 * phi

theorem twist_correction_identity (theta phi : Int) :
    correctTwist (applyTwist theta phi) phi = theta := by
  unfold correctTwist applyTwist
  omega

inductive Pauli where
  | I | X | Y | Z
  deriving DecidableEq, Repr

def applyPauli : Pauli → Int × Int → Int × Int
  | .I, (a, b) => (a, b)
  | .X, (a, b) => (b, a)
  | .Z, (a, b) => (a, -b)
  | .Y, (a, b) => (-b, -a)

theorem pauli_involution (p : Pauli) (v : Int × Int) :
    applyPauli p (applyPauli p v) = v := by
  rcases v with ⟨a, b⟩
  cases p <;> simp [applyPauli]

def lobePlus (signal noise : Int) : Int := signal + noise
def lobeMinus (signal noise : Int) : Int := -signal + noise

theorem counter_circulating_cancels_noise (signal noise : Int) :
    lobePlus signal noise - lobeMinus signal noise = 2 * signal := by
  unfold lobePlus lobeMinus
  omega

-- ============================================================
-- 4. Latency Lower Bound & Zero-Added-Latency Iff Theorem
-- ============================================================

structure LatencyBudgetNat where
  dOverC : Nat  -- direct distance / c (in exact integer ticks, e.g. nanoseconds)
  h      : Nat  -- handshake overhead
  r      : Nat  -- retransmission overhead
  q      : Nat  -- queuing overhead
  p      : Nat  -- processing overhead
  m      : Nat  -- medium slowdown overhead
  s      : Nat  -- path stretch overhead
  deriving DecidableEq, Repr

def addedLatency (b : LatencyBudgetNat) : Nat :=
  b.h + b.r + b.q + b.p + b.m + b.s

def totalLatency (b : LatencyBudgetNat) : Nat :=
  b.dOverC + addedLatency b

theorem total_latency_ge_light_time (b : LatencyBudgetNat) :
    b.dOverC ≤ totalLatency b := by
  unfold totalLatency addedLatency
  omega

theorem added_latency_zero_iff (b : LatencyBudgetNat) :
    addedLatency b = 0 ↔
      b.h = 0 ∧ b.r = 0 ∧ b.q = 0 ∧ b.p = 0 ∧ b.m = 0 ∧ b.s = 0 := by
  unfold addedLatency
  omega

theorem total_equals_light_time_iff (b : LatencyBudgetNat) :
    totalLatency b = b.dOverC ↔
      b.h = 0 ∧ b.r = 0 ∧ b.q = 0 ∧ b.p = 0 ∧ b.m = 0 ∧ b.s = 0 := by
  unfold totalLatency addedLatency
  omega


-- ============================================================
-- 5. Twisted-Pair & Gradiometer Cancellation Invariants
-- ============================================================

def alternatingUniform : Nat → Int → Int
  | 0, _     => 0
  | 1, b     => b
  | n + 2, b => b - b + alternatingUniform n b

theorem alternating_even_lobes_cancel_uniform (k : Nat) (b : Int) :
    alternatingUniform (2 * k) b = 0 := by
  induction k with
  | zero => rfl
  | succ k ih =>
    have hstep : 2 * (k + 1) = (2 * k) + 2 := by omega
    rw [hstep]
    unfold alternatingUniform
    rw [ih]
    omega

theorem second_order_gradiometer_cancels_linear (b0 g x0 dx : Int) :
    (b0 + g * x0) - 2 * (b0 + g * (x0 + dx)) + (b0 + g * (x0 + 2 * dx)) = 0 := by
  have h1 : g * (x0 + dx) = g * x0 + g * dx := Int.mul_add g x0 dx
  have h2 : g * (x0 + 2 * dx) = g * x0 + g * (2 * dx) := Int.mul_add g x0 (2 * dx)
  have h3 : g * (2 * dx) = 2 * (g * dx) := by
    rw [Int.mul_comm 2 dx, ← Int.mul_assoc, Int.mul_comm (g * dx) 2]
  omega

end SpectreNetV2

#print axioms SpectreNetV2.sorry_never_accepted
#print axioms SpectreNetV2.disallowed_axiom_never_accepted
#print axioms SpectreNetV2.falsified_claim_not_accepted
#print axioms SpectreNetV2.accepted_implies_verified
#print axioms SpectreNetV2.seq_monotone
#print axioms SpectreNetV2.fresh_seq_strictly_increases
#print axioms SpectreNetV2.replay_idempotent
#print axioms SpectreNetV2.twist_correction_identity
#print axioms SpectreNetV2.pauli_involution
#print axioms SpectreNetV2.counter_circulating_cancels_noise
#print axioms SpectreNetV2.total_latency_ge_light_time
#print axioms SpectreNetV2.added_latency_zero_iff
#print axioms SpectreNetV2.total_equals_light_time_iff

#print axioms SpectreNetV2.alternating_even_lobes_cancel_uniform
#print axioms SpectreNetV2.second_order_gradiometer_cancels_linear
