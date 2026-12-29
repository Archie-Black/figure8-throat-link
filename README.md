# The Figure-8 Throat Link: A Noise-Cancelling Entanglement-Assisted Topology for Zero-Added-Latency Cislunar Quantum Networks

**John Robitaille (Dark Horse)** · December 28, 2026

Publication page: [https://osv01d.org/figure8-throat-link/](https://osv01d.org/figure8-throat-link/) · [Paper (PDF)](paper/paper.pdf)

## Abstract

Cislunar communications over the mean Earth–Moon distance (d = 384,400.0 km) face an irreducible vacuum one-way light-time floor of d/c = 1.282220 s, yet conventional protocol stacks commonly inflate end-to-end delivery latency to several times d/c through round-trip handshakes, automatic repeat request (ARQ) retransmissions, buffering, and suboptimal routing. This paper presents and analyzes the Figure-8 Throat Link, a noise-cancelling, entanglement-assisted link topology originated by the author. Scope and limitations stated up front: the Figure-8 Throat Link is a mathematical, formally verified, and deterministically simulated architectural model, not a demonstrated physical device. Total latency cannot be shorter than the light-travel time, L_tot ≥ d/c, with c = 299,792.458 km/s. Endpoint “nested throat spheres” are treated as a phenomenological decoherence-shielding model, and references to ER = EPR and traversable wormholes serve solely as conceptual motivation.

In the model, each half of a pre-shared entangled pair resides in a counter-circulating lobe of a figure-8 topology so that uniform common-mode phase noise cancels identically while differential signal doubles, generalizing the twisted-pair and gradiometer principle (originally motivated by crossed ignition-wire transient cancellation). Higher-order weighted chains—specifically (+1, −2, +1) and (+1, −1, −1, +1)—cancel both uniform fields and linear spatial gradients identically. The central crossing acts as an entanglement-swapping repeater node whose mutual coupling κ(θ, Δz) = |cos θ| / (1 + (Δz/d₀)²) vanishes at θ = 90° and is further suppressed by vertical separation Δz > 0. A twist angle φ acts as a calibrated 2φ phase dial under the teleportation law |ψ_out⟩ = σ_m R_z(2φ) |ψ_in⟩, recovered via σ_m† and R_z(−2φ̂) using two classical Bell-measurement bits; under twist calibration error ε = φ̂ − φ, state fidelity follows F(ε) = cos²(ε) (reproduced numerically to |ΔF| ≤ 4.44 × 10⁻¹⁶). All 15 core protocol, algebraic, gradiometer, and relativistic-bound invariants are machine-checked in pure-Init Lean 4 with zero sorry and standard axioms only. Under a six-term added-latency decomposition (L_add = L_tot − d/c), the model reduces Earth–Moon one-way latency from a conventional silica-equivalent reference of 5.087228 s (L_add = 3.805008 s, stretch 3.968×)—and a vacuum conventional reference of 4.389549 s (3.423×)—to 1.282420 s (L_add = 0.200 ms, stretch 1.000156×).

## Scope and limitations

- **Model, not a demonstrated device.** No physical nested throat sphere, cislunar entanglement-swapping figure-8 link, or twist-calibrated optical repeater has been built or tested. All latency values and other numerical results come from the mathematical and software model.
- **Phenomenological decoherence scaling.** The nested shielding law is a simplified parameterization. Diminishing returns, thermal-load constraints, and optical coupling losses in real quantum memories are not modeled microscopically.
- **Entanglement distribution.** Zero handshake time assumes purified entangled pairs are distributed in advance. Diffraction loss, background solar photons, and purification impose background power and throughput costs.
- **Residual noise.** Balanced lobes cancel uniform fields, and second-order chains also cancel linear gradients. Quadratic gradients, localized transients, and time-varying disturbances require additional compensation.
- **Conceptual terminology.** References to ER = EPR and traversable wormholes are conceptual motivation only and do not imply spacetime engineering.

Lean checks the stated discrete and algebraic invariants. It does not establish the physical assumptions of the model.

## Contents

- `paper/` — paper as PDF and LaTeX source, vector figures, and figure-generation script
- `lean/SpectreNetV2Protocol.lean` — Lean 4 formalization (15 theorems)
- `model/geometry.py` — geometry, noise-cancellation, and latency model (Python standard library only)
- `model/test_geometry.py` — standalone geometry tests and simulation report

## Reproduce the numbers and figures

Run from the repository root with Python 3.9 or newer.

```bash
# Run the geometry tests
python3 model/test_geometry.py

# Print the simulated fidelity, noise cancellation, coherence, and latency values
python3 model/test_geometry.py --report

# Regenerate the four vector figures in paper/figures/
python3 -m pip install matplotlib numpy
python3 paper/generate_figures.py

# Build the paper (requires pdflatex and the LaTeX packages listed in paper/paper.tex)
cd paper
pdflatex -interaction=nonstopmode paper.tex
pdflatex -interaction=nonstopmode paper.tex
```

## Check the Lean file

The file uses only Lean 4's built-in `Init` library; no Mathlib or other dependencies are needed. With [elan](https://github.com/leanprover/elan) installed, run from the repository root:

```bash
elan toolchain install leanprover/lean4:v4.36.0
cd lean
lean +leanprover/lean4:v4.36.0 SpectreNetV2Protocol.lean
```

The paper also reports verification with Lean 4.37.1. The end of the file runs `#print axioms` for all 15 theorems. A successful check exits with code 0. The file contains 0 `sorry`, 0 `admit`, and no custom axioms, and every reported axiom is within `propext`, `Classical.choice`, and `Quot.sound`.

## Citation and license

See [CITATION.cff](CITATION.cff). Text, figures, and the Lean formalization are licensed under [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/); the Python model and tests are under the MIT License. See [LICENSE](LICENSE).
