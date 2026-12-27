/-!
T1 / M6: ISBN-10 phát hiện mọi lỗi sai một chữ số và mọi lỗi đổi chỗ hai chữ số kề nhau.
Chỉ dùng thư viện lõi của Lean 4 (không cần Mathlib). Kiểm tra: `lean ISBN10.lean`
-/
namespace ISBN10

/-- Tổng Σ (i + k + 1) · xᵢ, với k là số chữ số đứng trước danh sách. -/
def wsum (k : Nat) : List Nat → Nat
  | [] => 0
  | a :: s => (k + 1) * a + wsum (k + 1) s

/-- Từ mã hợp lệ: 10 ký hiệu, mỗi ký hiệu < 11, tổng trọng số chia hết cho 11. -/
def Valid (w : List Nat) : Prop :=
  w.length = 10 ∧ (∀ d ∈ w, d < 11) ∧ wsum 0 w % 11 = 0

theorem wsum_append (k : Nat) (p s : List Nat) :
    wsum k (p ++ s) = wsum k p + wsum (k + p.length) s := by
  induction p generalizing k with
  | nil => simp [wsum]
  | cons a p ih =>
    have h : k + 1 + p.length = k + (p.length + 1) := by omega
    rw [List.cons_append]
    simp only [wsum, List.length_cons]
    rw [ih (k + 1), h]
    omega

/-- Tính chất của số nguyên tố 11, kiểm tra trên mọi trường hợp. -/
theorem weight_inj : ∀ (j : Fin 10) (a b : Fin 11),
    (j.val + 1) * a.val % 11 = (j.val + 1) * b.val % 11 → a = b := by decide

/-- Định lý 1: thay một chữ số bằng chữ số khác thì từ mã không còn hợp lệ. -/
theorem single_error (p s : List Nat) (a b : Nat)
    (hw : Valid (p ++ a :: s)) (hb : b < 11) (hab : a ≠ b) :
    ¬ Valid (p ++ b :: s) := by
  intro hv
  obtain ⟨hlen, hdig, hsum⟩ := hw
  obtain ⟨_, _, hsum'⟩ := hv
  have ha : a < 11 := hdig a (by simp)
  have hp : p.length < 10 := by
    simp only [List.length_append, List.length_cons] at hlen; omega
  simp only [wsum_append, wsum, Nat.zero_add] at hsum hsum'
  have h : (p.length + 1) * a % 11 = (p.length + 1) * b % 11 := by omega
  have := weight_inj ⟨p.length, hp⟩ ⟨a, ha⟩ ⟨b, hb⟩ h
  exact hab (Fin.mk.inj_iff.mp this)

/-- Định lý 2: đổi chỗ hai chữ số kề nhau khác nhau thì từ mã không còn hợp lệ. -/
theorem adjacent_swap (p s : List Nat) (a b : Nat)
    (hw : Valid (p ++ a :: b :: s)) (hab : a ≠ b) :
    ¬ Valid (p ++ b :: a :: s) := by
  intro hv
  obtain ⟨_, hdig, hsum⟩ := hw
  obtain ⟨_, _, hsum'⟩ := hv
  have ha : a < 11 := hdig a (by simp)
  have hb : b < 11 := hdig b (by simp)
  simp only [wsum_append, wsum, Nat.zero_add, Nat.succ_mul (p.length + 1)] at hsum hsum'
  omega

end ISBN10

#print axioms ISBN10.single_error
#print axioms ISBN10.adjacent_swap
