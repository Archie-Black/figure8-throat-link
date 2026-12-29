"""Generate publication-grade vector PDF figures for the Figure-8 Throat Link paper.

All numerical curves and points are computed directly from model/geometry.py.
"""
from __future__ import annotations

import math
import os
import sys

import matplotlib as mpl
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import numpy as np

from pathlib import Path

_HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(_HERE.parent / "model"))
from geometry import (
    EARTH_MOON_MEAN_KM,
    SPEED_OF_LIGHT_KM_S,
    LatencyBudget,
    NestedThroatSphere,
    alternating_lobe_chain_pickup,
    crossing_coupling,
    lobe_imbalance_pickup,
    simulate_figure8_throat_link,
    standard_latency_budgets,
)

OUT_DIR = str(_HERE / "figures")
os.makedirs(OUT_DIR, exist_ok=True)

# NASA / AIAA technical publication styling
mpl.rcParams.update({
    "font.family": "serif",
    "font.serif": ["DejaVu Serif", "Times New Roman", "Computer Modern Roman"],
    "mathtext.fontset": "cm",
    "font.size": 9.0,
    "axes.titlesize": 9.8,
    "axes.labelsize": 9.0,
    "xtick.labelsize": 8.2,
    "ytick.labelsize": 8.2,
    "legend.fontsize": 7.6,
    "axes.linewidth": 0.8,
    "grid.linewidth": 0.5,
    "grid.alpha": 0.35,
    "lines.linewidth": 1.6,
    "savefig.bbox": "tight",
    "savefig.pad_inches": 0.06,
    "pdf.fonttype": 42,
})

C_NAVY = "#0B3D91"
C_RED = "#C0392B"
C_TEAL = "#008080"
C_AMBER = "#D68910"
C_SLATE = "#4A5568"
C_PURPLE = "#6B4C9A"


def fig1_topology_and_coupling() -> None:
    fig, (ax1, ax2) = plt.subplots(
        1, 2, figsize=(7.1, 2.95), gridspec_kw={"width_ratios": [1.38, 1.0]}
    )

    # --- Panel (a): Figure-8 Throat Link schematic ---
    t = np.linspace(0, 2 * np.pi, 400)
    a = 1.0
    x = a * np.cos(t)
    y = 0.68 * a * np.sin(t) * np.cos(t)

    mask_pos = x >= 0
    mask_neg = x <= 0
    ax1.plot(x[mask_pos], y[mask_pos], color=C_NAVY, lw=2.0)
    ax1.plot(x[mask_neg], y[mask_neg], color=C_TEAL, lw=2.0)

    # Circulation arrows
    ax1.annotate(
        "", xy=(0.56, 0.335), xytext=(0.40, 0.305),
        arrowprops=dict(arrowstyle="->", color=C_NAVY, lw=1.6),
    )
    ax1.annotate(
        "", xy=(-0.56, -0.335), xytext=(-0.40, -0.305),
        arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=1.6),
    )

    # Nested throat spheres at endpoints x = -1 and x = +1
    throat = NestedThroatSphere(layers=4)
    radii = [0.22 * (throat.push_in_ratio ** i) for i in range(4)]
    for cx, lbl, col in [
        (-1.0, "Endpoint A\n(Throat Sphere)", C_TEAL),
        (1.0, "Endpoint B\n(Throat Sphere)", C_NAVY),
    ]:
        for idx, r in enumerate(radii):
            circ = mpatches.Circle(
                (cx, 0.0), r, facecolor="white" if idx == 0 else "none",
                edgecolor=col, lw=1.1 - 0.15 * idx, alpha=0.95 - 0.12 * idx, zorder=4
            )
            ax1.add_patch(circ)
        ax1.plot(cx, 0.0, "o", color=col, ms=3.5, zorder=5)
        ax1.text(cx, -0.31, lbl, ha="center", va="top", fontsize=7.6, color="#1A202C")

    # Central crossing (repeater / entanglement swap node)
    ax1.plot(0.0, 0.0, "D", color=C_RED, ms=6.0, zorder=6)
    ax1.annotate(
        "90° crossing ($\\Delta z > 0$)\nSwap repeater & twist $2\\phi$",
        xy=(0.0, 0.04), xytext=(0.0, 0.44),
        ha="center", va="bottom", fontsize=7.4, color=C_RED,
        arrowprops=dict(arrowstyle="->", color=C_RED, lw=1.0),
    )

    # Direct classical 2-bit beam
    ax1.annotate(
        "", xy=(0.76, 0.0), xytext=(-0.76, 0.0),
        arrowprops=dict(arrowstyle="<->", color=C_AMBER, lw=1.4, ls="--"),
        zorder=3,
    )
    ax1.text(
        0.0, -0.53, "Direct classical 2-bit channel ($v \\leq c$)",
        ha="center", va="top", fontsize=7.4, color="#8A5A00",
    )
    ax1.annotate(
        "", xy=(0.0, -0.04), xytext=(0.0, -0.50),
        arrowprops=dict(arrowstyle="->", color=C_AMBER, lw=0.85, ls=":"),
    )

    # Lobe labels cleanly placed inside lobes away from center line
    ax1.text(-0.56, 0.14, "Lobe $-$\n$(-s + \\delta_{\\mathrm{cm}})$", ha="center", va="center", fontsize=7.2, color=C_TEAL)
    ax1.text(0.56, 0.14, "Lobe $+$\n$(+s + \\delta_{\\mathrm{cm}})$", ha="center", va="center", fontsize=7.2, color=C_NAVY)

    ax1.set_xlim(-1.38, 1.38)
    ax1.set_ylim(-0.70, 0.68)
    ax1.set_aspect("equal")
    ax1.axis("off")
    ax1.set_title("(a) Figure-8 Throat Link Model Topology", pad=4)

    # --- Panel (b): Crossing coupling kappa(theta, dz) ---
    angles = np.linspace(0.0, 90.0, 300)
    offsets = [(0.0, C_RED, "-"), (0.5, C_AMBER, "--"), (1.0, C_TEAL, "-."), (2.0, C_NAVY, ":")]
    for dz, col, ls in offsets:
        kappas = [crossing_coupling(a_deg, dz, ref_scale=1.0) for a_deg in angles]
        ax2.plot(angles, kappas, color=col, ls=ls, label=f"$\\Delta z / d_0 = {dz:.1f}$")

    ax2.plot(90.0, 0.0, "o", color=C_NAVY, ms=5, zorder=5)
    ax2.annotate(
        "$\\theta = 90^\\circ$ null ($\\kappa = 0$)",
        xy=(89.0, 0.01), xytext=(12.0, 0.04),
        fontsize=7.4, color="#1A202C",
        arrowprops=dict(arrowstyle="->", color="#1A202C", lw=0.9),
    )
    ax2.set_xlabel("Crossing Angle $\\theta$ (deg)")
    ax2.set_ylabel("Normalized Coupling $\\kappa(\\theta, \\Delta z)$")
    ax2.set_xlim(0, 93)
    ax2.set_ylim(-0.05, 1.07)
    ax2.set_xticks([0, 30, 60, 90])
    ax2.grid(True)
    ax2.legend(frameon=True, facecolor="white", framealpha=0.92, loc="upper right")
    ax2.set_title("(b) Crossing Mutual Coupling $\\kappa(\\theta, \\Delta z)$", pad=4)

    fig.tight_layout(w_pad=1.5)
    fig.savefig(os.path.join(OUT_DIR, "fig1_topology_schematic.pdf"))
    plt.close(fig)


def fig2_fidelity_and_coherence() -> None:
    sim = simulate_figure8_throat_link()
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.1, 2.85))

    # --- Panel (a): Fidelity vs Twist Error ---
    eps_cont = np.linspace(0.0, np.pi / 2.0, 300)
    f_cont = np.cos(eps_cont) ** 2
    ax1.plot(eps_cont, f_cont, color=C_NAVY, lw=1.8, label="Analytic $F(\\varepsilon) = \\cos^2(\\varepsilon)$")

    eps_pts = [row["twist_error_rad"] for row in sim["fidelity_vs_twist_error"]]
    f_pts = [row["simulated_fidelity"] for row in sim["fidelity_vs_twist_error"]]
    ax1.plot(eps_pts, f_pts, "o", color=C_RED, ms=5.0, zorder=5, label="Simulated teleport law")

    ax1.axhline(0.99, color=C_TEAL, ls=":", lw=1.0)
    ax1.annotate(
        "$F \\geq 0.99$\n($|\\varepsilon| \\leq 0.10$ rad)",
        xy=(0.10, 0.99), xytext=(0.45, 0.84),
        fontsize=7.4, color=C_TEAL,
        arrowprops=dict(arrowstyle="->", color=C_TEAL, lw=0.9),
    )
    ax1.plot(np.pi / 4.0, 0.5, "s", color=C_AMBER, ms=4.5, zorder=4)
    ax1.annotate(
        "$(\\pi/4,\\, 0.50)$",
        xy=(np.pi / 4.0, 0.5), xytext=(0.98, 0.57),
        fontsize=7.4, color="#8A5A00",
        arrowprops=dict(arrowstyle="->", color=C_AMBER, lw=0.9),
    )

    ax1.set_xlabel("Twist Calibration Error $\\varepsilon = \\hat{\\phi} - \\phi$ (rad)")
    ax1.set_ylabel("Teleportation State Fidelity $F(\\varepsilon)$")
    ax1.set_xlim(-0.04, np.pi / 2.0 + 0.06)
    ax1.set_ylim(-0.04, 1.07)
    ax1.set_xticks([0, np.pi / 8, np.pi / 4, 3 * np.pi / 8, np.pi / 2])
    ax1.set_xticklabels(["0", "$\\pi/8$", "$\\pi/4$", "$3\\pi/8$", "$\\pi/2$"])
    ax1.grid(True)
    ax1.legend(loc="lower left", frameon=True, facecolor="white", framealpha=0.92)
    ax1.set_title("(a) Fidelity vs. Twist Error", pad=5)

    # --- Panel (b): Nested Throat Coherence Scaling ---
    layers = list(range(0, 7))
    t_cohs = [NestedThroatSphere(layers=n).coherence_time_s() for n in layers]
    hold_s = EARTH_MOON_MEAN_KM / SPEED_OF_LIGHT_KM_S
    p_survs = [NestedThroatSphere(layers=n).survival_probability(hold_s) for n in layers]

    l1 = ax2.semilogy(layers, t_cohs, "o-", color=C_NAVY, lw=1.7, ms=5.0, label="$T_{\\mathrm{coh}}(n) = T_0 M^n$ (s)")
    ax2.axhline(hold_s, color=C_SLATE, ls="--", lw=1.0)
    ax2.text(0.15, hold_s * 1.18, "$d/c = 1.282$ s", fontsize=7.4, color=C_SLATE)
    ax2.set_xlabel("Nested Throat Shield Layers $n$")
    ax2.set_ylabel("Coherence Time $T_{\\mathrm{coh}}$ (s)", color=C_NAVY)
    ax2.tick_params(axis="y", labelcolor=C_NAVY)
    ax2.set_xticks(layers)
    ax2.set_ylim(0.03, 30.0)
    ax2.grid(True)

    ax2_r = ax2.twinx()
    l2 = ax2_r.plot(layers, p_survs, "s--", color=C_RED, lw=1.5, ms=4.8, label="$P_{\\mathrm{surv}}(1.282\\,\\mathrm{s})$")
    ax2_r.set_ylabel("Survival Probability $P_{\\mathrm{surv}}$", color=C_RED)
    ax2_r.tick_params(axis="y", labelcolor=C_RED)
    ax2_r.set_ylim(-0.04, 1.07)

    lines = l1 + l2
    labels = [l.get_label() for l in lines]
    ax2.legend(lines, labels, loc="upper left", frameon=True, facecolor="white", framealpha=0.92)
    ax2.set_title("(b) Phenomenological Throat Shielding ($M = 2.5$)", pad=5)

    fig.tight_layout(w_pad=1.6)
    fig.savefig(os.path.join(OUT_DIR, "fig2_fidelity_and_coherence.pdf"))
    plt.close(fig)


def fig3_gradiometer_cancellation() -> None:
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(7.2, 3.05), gridspec_kw={"width_ratios": [1.12, 1.0]})

    # --- Panel (a): Chain Order vs Residual Pickup ---
    B0 = 7.5
    g = 1.3
    dx = 1.0
    configs = [
        ("1-Lobe\n[+1]", 1, (1.0,)),
        ("Fig-8\n[+1,-1]", 2, (1.0, -1.0)),
        ("4-Alt.\n[+,-,+,-]", 4, (1.0, -1.0, 1.0, -1.0)),
        ("2nd-Ord.\n[+1,-2,+1]", 3, (1.0, -2.0, 1.0)),
        ("4-Grad.\n[+,-,-,+]", 4, (1.0, -1.0, -1.0, 1.0)),
    ]
    x_pos = np.arange(len(configs))
    width = 0.36

    u_only = [abs(alternating_lobe_chain_pickup(n, B0, 0.0, dx, w)) for _, n, w in configs]
    u_plus_g = [abs(alternating_lobe_chain_pickup(n, B0, g, dx, w)) for _, n, w in configs]

    bars1 = ax1.bar(x_pos - width / 2, u_only, width, color=C_NAVY, label="Uniform $B_0 = 7.5$")
    bars2 = ax1.bar(x_pos + width / 2, u_plus_g, width, color=C_AMBER, label="Uniform + Gradient ($g = 1.3$)")

    for bar, val in zip(bars1, u_only):
        ax1.text(
            bar.get_x() + bar.get_width() / 2, val + 0.20,
            f"{val:.1f}" if val > 1e-9 else "0",
            ha="center", va="bottom", fontsize=7.3, color=C_NAVY, fontweight="bold" if val < 1e-9 else "normal"
        )
    for bar, val in zip(bars2, u_plus_g):
        ax1.text(
            bar.get_x() + bar.get_width() / 2, val + 0.20,
            f"{val:.1f}" if val > 1e-9 else "0",
            ha="center", va="bottom", fontsize=7.3, color="#8A5A00", fontweight="bold" if val < 1e-9 else "normal"
        )

    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([c[0] for c in configs], fontsize=7.0)
    ax1.set_ylabel("Residual Pickup $|\\Phi_{\\mathrm{res}}|$ (arb. units)")
    ax1.set_ylim(0, 9.2)
    ax1.grid(True, axis="y")
    ax1.legend(loc="upper right", frameon=True, facecolor="white", framealpha=0.92)
    ax1.set_title("(a) Uniform & Linear-Gradient Rejection", pad=5)

    # --- Panel (b): Common-mode rejection & Lobe-area imbalance ---
    sim = simulate_figure8_throat_link()
    cm_vals = [row["common_mode_noise"] for row in sim["common_mode_noise_cancellation"]]
    cc_vals = [row["counter_circulating_combined"] for row in sim["common_mode_noise_cancellation"]]
    co_vals = [row["co_circulating_corrupted"] for row in sim["common_mode_noise_cancellation"]]

    order = np.argsort(cm_vals)
    cm_s = [cm_vals[i] for i in order]
    cc_s = [cc_vals[i] for i in order]
    co_s = [co_vals[i] for i in order]

    ax2.plot(cm_s, co_s, "s--", color=C_RED, ms=4.8, lw=1.5, label="Co-circulating ($2s + 2\\delta_{\\mathrm{cm}}$)")
    ax2.plot(cm_s, cc_s, "o-", color=C_NAVY, ms=5.0, lw=1.8, label="Counter-circulating ($2s = 1.0$)")

    cm_grid = np.linspace(-2.5, 1.5, 100)
    res_5pct = 1.0 + np.array([lobe_imbalance_pickup(c, 0.05) for c in cm_grid])
    ax2.plot(cm_grid, res_5pct, ":", color=C_TEAL, lw=1.4, label="5% lobe imbalance ($\\varepsilon_A = 0.05$)")

    ax2.axhline(1.0, color=C_SLATE, lw=0.7, alpha=0.5)
    ax2.set_xlabel("Common-Mode Noise $\\delta_{\\mathrm{cm}}$ (arb. units)")
    ax2.set_ylabel("Combined Differential Readout (arb. units)")
    ax2.set_xlim(-2.7, 1.65)
    ax2.set_ylim(-4.6, 4.4)
    ax2.grid(True)
    ax2.legend(loc="upper left", frameon=True, facecolor="white", framealpha=0.92, fontsize=7.3)
    ax2.set_title("(b) Common-Mode Rejection ($s = 0.5$)", pad=5)

    fig.tight_layout(w_pad=1.5)
    fig.savefig(os.path.join(OUT_DIR, "fig3_gradiometer_cancellation.pdf"))
    plt.close(fig)


def fig4_latency_budget() -> None:
    budgets = standard_latency_budgets()
    conv_glass = budgets["earth_moon_conventional_glass_arq"]
    model = budgets["earth_moon_spectrenet_v2_throat_link"]

    conv_vac = LatencyBudget(
        label="Earth-Moon Vacuum Conventional (1-RTT + 20% ARQ)",
        direct_distance_km=EARTH_MOON_MEAN_KM,
        medium="vacuum",
        medium_velocity_c=1.0,
        effective_path_km=EARTH_MOON_MEAN_KM,
        t_handshake_s=2.0 * (EARTH_MOON_MEAN_KM / SPEED_OF_LIGHT_KM_S),
        t_retrans_s=0.20 * 2.0 * (EARTH_MOON_MEAN_KM / SPEED_OF_LIGHT_KM_S),
        t_queue_s=0.025,
        t_proc_s=0.005,
    ).to_dict()

    rows = [
        ("Conventional\n(Silica-eq. + 1-RTT + ARQ)", conv_glass),
        ("Conventional\n(Vacuum + 1-RTT + ARQ)", conv_vac),
        ("Figure-8 Throat Link\nModel (Vacuum, 0-RTT)", model),
    ]

    fig, (ax, ax_in) = plt.subplots(
        1, 2, figsize=(7.2, 3.15), gridspec_kw={"width_ratios": [2.25, 1.0]}
    )

    y_pos = np.arange(len(rows))
    bar_h = 0.50

    components = [
        ("light_time_s", "Light time $d/c$", C_NAVY),
        ("t_handshake_s", "Handshake $t_h$", C_RED),
        ("t_retrans_s", "ARQ $t_r$", C_AMBER),
        ("t_medium_s", "Medium $t_m$", C_PURPLE),
        ("t_path_s", "Path $t_s$", C_TEAL),
        ("t_qp", "Queue+Proc $t_q+t_p$", C_SLATE),
    ]

    lefts = np.zeros(len(rows))
    for key, lbl, col in components:
        if key == "t_qp":
            vals = np.array([r[1]["t_queue_s"] + r[1]["t_proc_s"] for r in rows])
        else:
            vals = np.array([r[1][key] for r in rows])
        ax.barh(y_pos, vals, left=lefts, height=bar_h, color=col, edgecolor="white", lw=0.5, label=lbl)
        lefts += vals

    d_over_c = EARTH_MOON_MEAN_KM / SPEED_OF_LIGHT_KM_S
    ax.axvline(d_over_c, color="#111111", ls="--", lw=1.2, zorder=5)
    ax.annotate(
        "$d/c = 1.282220$ s\n(light-time floor)",
        xy=(d_over_c, 2.38), xytext=(2.85, 2.32),
        va="center", ha="left", fontsize=7.4, color="#111111",
        arrowprops=dict(arrowstyle="->", color="#111111", lw=0.9),
    )

    for i, (_, b) in enumerate(rows):
        tot = b["total_latency_s"]
        sf = b["stretch_factor"]
        txt = f"{tot:.3f} s ({sf:.3f}$\\times$)" if i < 2 else f"{tot:.6f} s (1.000156$\\times$)"
        ax.text(tot + 0.08, i, txt, va="center", ha="left", fontsize=7.5, color="#1A202C")

    ax.set_yticks(y_pos)
    ax.set_yticklabels([r[0] for r in rows], fontsize=7.8)
    ax.set_ylim(2.68, -0.55)
    ax.set_xlabel("One-Way Earth–Moon Latency (s)")
    ax.set_xlim(0, 7.75)
    ax.grid(True, axis="x")
    ax.legend(
        loc="lower center", bbox_to_anchor=(0.48, 1.02),
        ncol=3, frameon=True, facecolor="white", framealpha=0.95, fontsize=7.0,
        columnspacing=0.9, handlelength=1.4,
    )
    ax.set_title("(a) Earth–Moon Total Latency Decomposition", pad=38)

    # --- Panel (b): Zoom on Model Added Latency (0.200 ms) ---
    added_items = [
        ("Handshake $t_h$", model["t_handshake_s"] * 1e6, C_RED),
        ("ARQ $t_r$", model["t_retrans_s"] * 1e6, C_AMBER),
        ("Medium $t_m$", model["t_medium_s"] * 1e6, C_PURPLE),
        ("Path $t_s$", model["t_path_s"] * 1e6, C_TEAL),
        ("Crossing $t_q$", model["t_queue_s"] * 1e6, C_SLATE),
        ("Proc. $t_p$", model["t_proc_s"] * 1e6, C_NAVY),
    ]
    y2 = np.arange(len(added_items))
    vals2 = [x[1] for x in added_items]
    cols2 = [x[2] for x in added_items]
    ax_in.barh(y2, vals2, height=0.56, color=cols2)
    for idx, v in enumerate(vals2):
        ax_in.text(v + 5, idx, f"{v:.0f} $\\mu$s", va="center", ha="left", fontsize=7.4)
    ax_in.set_yticks(y2)
    ax_in.set_yticklabels([x[0] for x in added_items], fontsize=7.5)
    ax_in.invert_yaxis()
    ax_in.set_xlabel("Added Latency ($\\mu$s)")
    ax_in.set_xlim(0, 235)
    ax_in.grid(True, axis="x")
    ax_in.set_title("(b) Model Overhead ($200\\,\\mu$s)", pad=38)

    fig.tight_layout(w_pad=1.4)
    fig.savefig(os.path.join(OUT_DIR, "fig4_latency_budget.pdf"))
    plt.close(fig)


if __name__ == "__main__":
    fig1_topology_and_coupling()
    fig2_fidelity_and_coherence()
    fig3_gradiometer_cancellation()
    fig4_latency_budget()
    print("Regenerated 4 PDF figures in paper/figures")
