"""Standalone tests for the Figure-8 Throat Link geometry model (standard library only).

Run: python3 model/test_geometry.py
"""
import json
import math
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from geometry import (  # noqa: E402
    EARTH_MOON_MEAN_KM,
    SPEED_OF_LIGHT_KM_S,
    Figure8ThroatLinkModel,
    LatencyBudget,
    NestedThroatSphere,
    alternating_lobe_chain_pickup,
    apply_teleport_law,
    counter_circulating_readout,
    crossing_coupling,
    lobe_imbalance_pickup,
    simulate_figure8_throat_link,
    standard_latency_budgets,
    state_fidelity,
)


class GeometryTests(unittest.TestCase):
    def test_nested_throat_coherence(self):
        s0 = NestedThroatSphere(layers=0)
        s4 = NestedThroatSphere(layers=4)
        self.assertAlmostEqual(s0.coherence_time_s(), 0.05)
        self.assertAlmostEqual(s4.coherence_time_s(), 1.953125)
        self.assertGreater(s4.survival_probability(1.28), s0.survival_probability(1.28))

    def test_twist_and_pauli_recovery(self):
        psi = (1 / math.sqrt(2), 1 / math.sqrt(2))
        for pauli in ("I", "X", "Y", "Z"):
            out = apply_teleport_law(psi, 1.23, pauli, correction_phi_rad=1.23)
            self.assertTrue(math.isclose(state_fidelity(psi, out), 1.0, abs_tol=1e-12))

    def test_fidelity_under_twist_error(self):
        sim = simulate_figure8_throat_link()
        rows = sim["fidelity_vs_twist_error"]
        for row in rows:
            self.assertAlmostEqual(row["simulated_fidelity"], math.cos(row["twist_error_rad"]) ** 2, places=12)
        at_point_one = next(r for r in rows if r["twist_error_rad"] == 0.1)
        self.assertAlmostEqual(at_point_one["simulated_fidelity"], 0.990033, places=6)

    def test_common_mode_cancellation(self):
        _, _, combined = counter_circulating_readout(differential_signal=0.75, common_mode_noise=42.19)
        self.assertAlmostEqual(combined, 1.50, places=12)
        for row in simulate_figure8_throat_link()["common_mode_noise_cancellation"]:
            self.assertLess(row["residual_noise"], 1e-12)

    def test_gradiometers_and_crossing(self):
        self.assertAlmostEqual(lobe_imbalance_pickup(10.0, 0.0), 0.0, places=12)
        self.assertAlmostEqual(lobe_imbalance_pickup(10.0, 0.02), 0.2, places=12)
        for n in (2, 4, 6, 8):
            self.assertAlmostEqual(alternating_lobe_chain_pickup(n, 7.5), 0.0, places=12)
        for weights in ((1.0, -2.0, 1.0), (1.0, -1.0, -1.0, 1.0)):
            self.assertAlmostEqual(
                alternating_lobe_chain_pickup(len(weights), 7.5, 1.3, weights=weights), 0.0, places=12
            )
        self.assertAlmostEqual(crossing_coupling(90.0, 1.0), 0.0, places=12)
        self.assertLess(crossing_coupling(45.0, 2.0), crossing_coupling(45.0, 0.0))

    def test_earth_moon_latency(self):
        em = Figure8ThroatLinkModel().cislunar_earth_moon(twist_rad=math.pi / 4, repeater_hops=1)
        self.assertEqual(em.model_status, "MODEL_NOT_DEMONSTRATED_DEVICE")
        self.assertAlmostEqual(em.one_way_light_time_s, EARTH_MOON_MEAN_KM / SPEED_OF_LIGHT_KM_S, places=12)
        budgets = standard_latency_budgets()
        model = budgets["earth_moon_spectrenet_v2_throat_link"]
        glass = budgets["earth_moon_conventional_glass_arq"]
        self.assertAlmostEqual(model["light_time_s"], 1.282220, places=6)
        self.assertAlmostEqual(model["total_latency_s"], 1.282420, places=6)
        self.assertAlmostEqual(model["added_latency_s"], 0.000200, places=12)
        self.assertAlmostEqual(glass["total_latency_s"], 5.087228, places=6)

    def test_zero_added_latency_and_lower_bound(self):
        ideal = LatencyBudget("ideal", 1000.0, "vacuum", 1.0, 1000.0)
        self.assertEqual(ideal.added_latency_s, 0.0)
        self.assertEqual(ideal.stretch_factor, 1.0)
        glass = LatencyBudget("glass", 1000.0, "silica_glass", 0.68, 1000.0)
        self.assertGreater(glass.added_latency_s, 0.0)
        for budget in standard_latency_budgets().values():
            self.assertGreaterEqual(budget["total_latency_s"], budget["light_time_s"])

    def test_figure8_curve(self):
        model = Figure8ThroatLinkModel()
        pts = model.sample_curve(10.0, twist_rad=0.3, samples=128)
        self.assertEqual(len(pts), 129)
        self.assertAlmostEqual(pts[0][0], 10.0)
        for a, b in zip(pts[0], pts[-1]):
            self.assertAlmostEqual(a, b, places=12)
        with self.assertRaises(ValueError):
            model.sample_curve(0.0)


def vacuum_conventional_budget():
    d = EARTH_MOON_MEAN_KM
    light = d / SPEED_OF_LIGHT_KM_S
    return LatencyBudget(
        label="Earth-Moon Vacuum Conventional (1-RTT + 20% ARQ)",
        direct_distance_km=d,
        medium="vacuum",
        medium_velocity_c=1.0,
        effective_path_km=d,
        t_handshake_s=2.0 * light,
        t_retrans_s=0.20 * 2.0 * light,
        t_queue_s=0.025,
        t_proc_s=0.005,
    ).to_dict()


if __name__ == "__main__":
    if "--report" in sys.argv:
        result = simulate_figure8_throat_link()
        result["latency_budgets"]["earth_moon_conventional_vacuum"] = vacuum_conventional_budget()
        print(json.dumps(result, indent=2))
    else:
        unittest.main(verbosity=2)
