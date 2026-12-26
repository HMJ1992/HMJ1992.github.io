---
title: "Lean Says Yes to the Wrong Statement: Auditing Axioms on a 199,784-Line Proof"
date: 2026-12-13 09:30:08
updated: 2026-12-13 09:30:08
tags:
  - ai
categories:
  - AI
keywords: "lean, formal-verification, proofs, lean says yes to the wrong statement auditing axioms on a 199 784 line"
description: "A green Lean build proves the kernel accepted your terms, not that they match the paper. The axiom audit that catches the gap takes minutes"
cover: /img/covers/32017f8d.webp
abbrlink: "32017f8d"
---
*

A passing Lean build proves that the kernel accepted the terms you handed it. Whether those terms say what the paper says is a separate question, and it is the one you can audit in an afternoon.

On 12 December a verification page went up for the extended Riemann hypothesis formalisation in the openai/math repository. It reports that everything passes. Sandboxed build, 210 seconds, zero errors. Challenge files compiled against a pristine Mathlib with five sorry warnings. Kernel replay of 2,008 modules, all accepted. Two independent kernels, lean4lean and nanoda, agree with the default one. The proof is 1,081 modules and 199,784 lines of Lean on top of Mathlib, checked on a 192-core EPYC 9R45 with Lean v4.34.1 against Mathlib at d13f23b7.

All of that is real, and none of it is the interesting part. The page says so itself, in a sentence near the top: [whether the statements say what the papers claim](/posts/e082785a/) is a separate question, not settled by these checks.

That sentence is the whole lesson. A formal proof is a chain from premises to a conclusion, and the kernel checks the chain. The premises are whatever the author typed. If the statement in the challenge file is weaker than the theorem in the paper, the proof is correct and [the claim is unproven](/posts/dc7052ae/). This happens by accident far more often than by design, and the failure is invisible in a green build log.

## What each check actually rules out

The useful thing to take from that page is the shape of its table: every check answers one narrow question and leaves the rest open.

| Check | What a pass rules out | What it does not touch |
|---|---|---|
| Sandboxed build, no network | Syntax errors, missing imports, build non-determinism | Whether the statement is the intended one |
| Challenge files compiled | Your statement parses and typechecks against the same Mathlib | Whether the statement matches the paper |
| Mathlib byte-identical | A locally patched dependency | Anything inside your own modules |
| `#print axioms` | Hidden sorry, custom axioms, compiler-trust escapes | Whether the axioms are acceptable to you |
| Kernel replay | Elaborator bugs and unsound tactics | The statement |
| Second kernel (lean4lean, nanoda) | A single implementation's bug | The statement |

Six checks, five of them about the machinery, one about the assumptions, none about the claim. The claim is a translation problem, and translations are not machine-checked. Anyone reading a headline that says "proof verified" is reading about the middle column.

## Axioms are where a proof hides

`#print axioms` is the single most valuable command here, and almost nobody runs it on their own work. It lists every axiom a theorem depends on. In a clean proof you expect three: `propext`, `Classical.choice`, `Quot.sound`. Those are the standard classical foundations and Mathlib uses them everywhere. If `sorryAx` appears in that list, the theorem is not proved at all. It is assumed, and Lean will still build it and still print it.

```lean
import OAI.NumberTheory.ExtendedRiemannHypothesis.FormalConjectures
open OAI.NumberTheory

#print axioms ExtendedRiemannHypothesis.riemannHypothesis
-- 'riemannHypothesis' depends on axioms: [propext, Classical.choice, Quot.sound]
```

That is exactly what the page reports for all five theorems: precisely `propext`, `Classical.choice`, `Quot.sound`. No `sorryAx`, no `Lean.ofReduceBool`, no bespoke axiom smuggled in as a hypothesis. Whatever else is open, the foundation is not one of them.

The five sorry warnings on the challenge files are worth understanding before you treat them as a scandal. Those are the statement files, not the solution modules. A sorry in a statement file marks a definition that is declared rather than constructed, and the solution then supplies the construction. The distinction matters because it is the same shape as the most common real failure: a sorry left in a lemma that the main theorem consumes. The build stays green, the top-level theorem still prints, and the whole thing proves nothing at all.

## The statement is the attack surface

Here is the failure a green build cannot catch, in the smallest form that still illustrates it.

```lean
-- the paper claims: for all n >= 2, P(n)
theorem paper_claim : ∀ n : ℕ, 2 ≤ n → P n := by
  intro n hn
  exact proof_for_large_n n (by omega)

-- what actually got formalised, one hypothesis stronger
theorem formalised : ∀ n : ℕ, 1000 ≤ n → P n := by
  intro n hn
  exact proof_for_large_n n (by omega)
```

Both compile. Both are axiom-clean. One of them is a different theorem. The gap between "for all n at least 2" and "for all n at least 1000" is a thousand cases, and no kernel will ever tell you that you dropped them, because dropping hypotheses makes a theorem easier to state and easier to prove. Easier is always accepted. The checker is not on the side of the claim.

The verification page handles this the only way it can. It publishes the statement files verbatim, with a hash, and states plainly that the mapping from paper to statement sits outside the scope of the check. That is honest, and it is also the warning. The same honesty is available to you for free, and it is three lines in a README.

## Reproducing the check on your own repository

You do not need a 192-core machine to get the part that matters. Two minutes on a laptop gets you the axiom audit and the escape scan, which is where nearly all real problems live.

```bash
# 1. build, then dump the axiom list for every theorem that has one
lake build 2>&1 | tail -5
grep -rn "#print axioms" --include=*.lean . | head -20

# 2. count the escapes that make a theorem easier to prove
grep -rn --include=*.lean -E "\bsorry\b|\bnative_decide\b|\brun_cmd\b|^[[:space:]]*axiom " . \
  | grep -v "/.lake/" | wc -l

# 3. confirm the toolchain is the one you claim in the paper
cat lean-toolchain
lake env lean --version
```

Run that on a repository you did not write. The sorry count is usually zero. The native_decide count usually is not, and native_decide is a compiler-trust escape: it evaluates the proposition in compiled code and trusts the result. That is a defensible engineering choice and a real assumption, and it belongs in the same sentence as the theorem, not in a footnote.

## The number to put next to any verified claim

Before reading past the abstract of any formal verification announcement, look for three numbers: lines of proof, axioms, and sorryAx count. The page above gives all three, and that is why it is worth citing. 199,784 lines, three axioms, zero sorryAx, 2,008 modules replayed in 192 seconds on the default kernel and 410 on lean4lean. A page that reports a green build and omits its axioms has told you about its build system, not its mathematics.

Run the three commands above on your own lakefile today, write the axiom list and the escape count into the README beside the claim, and date it. Then the next time a verified proof lands in your feed you will have the template in hand, and you will know which column of the table the headline is talking about.

## FAQ

**Does a passing Lean build prove the paper's theorem is true?**

No. A passing build proves the kernel accepted the terms you handed it. Whether those statements say what the paper claims is a separate question, not settled by these checks. If the formalised statement is weaker than the paper's, the proof is correct and the claim is unproven.

**Which axioms should a clean Lean proof depend on?**

A clean proof should depend on exactly three: `propext`, `Classical.choice`, and `Quot.sound`. These are the standard classical foundations Mathlib uses everywhere. The verification page reports precisely these three for all five theorems, with no `sorryAx`, no `Lean.ofReduceBool`, and no bespoke axiom.

**What does `#print axioms` tell you that a green build does not?**

It lists every axiom a theorem depends on, so it reveals assumptions a build log hides. If `sorryAx` appears, the theorem is not proved at all — it is assumed, and Lean will still build and print it. A green build alone cannot distinguish a proved theorem from an assumed one.

**How can a formalised theorem differ from the paper's claim while still compiling?**

A formalised statement can drop hypotheses, making it weaker and easier to prove. For example, "for all n at least 2" versus "for all n at least 1000" both compile and are both axiom-clean, but the second is a different theorem. No kernel will flag the thousand missing cases, because easier is always accepted.

**What is `native_decide` and why does it matter?**

`native_decide` is a compiler-trust escape: it evaluates the proposition in compiled code and trusts the result. That is a defensible engineering choice and a real assumption, so it belongs in the same sentence as the theorem, not in a footnote. Counting escapes alongside the axiom list is where nearly all real problems live.

## Sources

- [github.com](https://github.com/digama0/lean4lean)
- [github.com](https://github.com/ammkrn/nanoda_lib)
