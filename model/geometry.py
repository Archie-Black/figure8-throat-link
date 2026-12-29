"""Core Route-Geometry & Zero-Added-Latency Budget Layer for SpectreNet v2.

Core route model: Figure-8 Throat Link (MODEL — NOT A DEMONSTRATED PHYSICAL DEVICE)
Components:
  1. Endpoints = Nested Throat Spheres: each push-in layer is smaller; modeled as layered
     decoherence shielding with a coherence-time multiplier per layer, each holding one half
     of an entangled pair as a quantum memory: T_coh(n) = T_0 * (multiplier ** n).
  2. Figure-8 = Link with counter-circulating lobes (+ and -): common-mode phase noise cancels
     (delta_cm - delta_cm = 0) and differential signal doubles (s - (-s) = 2s).
  3. Crossing = Entanglement-swapping node: chaining k figure-8 links forms a repeater network.
  4. Twist = Phase 2*phi on the entangled pair, used for frame calibration and steering.
  5. Throats + 2 classical bits = Channel:
     Teleport law: |psi_out> = sigma_m R_z(2*phi) |psi_in>, corrected by sigma_m^dag and R_z(-2*phi).

Headline Metric — Added Latency ("clearest zero latency fast networks"):
  added_latency_s = total_latency_s - (direct_distance_km / c)
  stretch_factor  = total_latency_s / (direct_distance_km / c)  (driven toward 1.0)
  Decomposed into 6 non-negative overhead terms:
    t_handshake + t_retrans + t_queue + t_proc + t_medium + t_path
  so total_latency_s >= direct_distance_km / c ALWAYS,
  and added_latency_s == 0 iff every overhead term == 0.

Earth-Moon one-way latency is strictly >= 1.282220 s.
"""
from __future__ import annotations

import cmath
import math
from abc import ABC, abstractmethod
from dataclasses import asdict, dataclass
from typing import Any, Callable, Dict, List, Optional, Sequence, Tuple

SPEED_OF_LIGHT_KM_S = 299_792.458
EARTH_MOON_MEAN_KM = 384_400.0
EARTH_MOON_PERIGEE_KM = 363_300.0
EARTH_MOON_APOGEE_KM = 405_500.0

MEDIUM_VELOCITY_FRACTION: Dict[str, float] = {
    "vacuum": 1.0,
    "hollow_core_fiber": 0.997,
    "cat8_copper": 0.78,
    "silica_glass": 0.68,
}


@dataclass(frozen=True)
class NestedThroatSphere:
    """Endpoint quantum memory modeled as n nested decoherence-shielding throat layers."""

    layers: int = 4
    base_coherence_s: float = 0.05
    layer_multiplier: float = 2.5
    initial_radius_m: float = 1.0
    push_in_ratio: float = 0.618

    def coherence_time_s(self) -> float:
        if self.layers < 0 or self.base_coherence_s < 0 or self.layer_multiplier < 1.0:
            raise ValueError("invalid nested throat sphere parameters")
        return self.base_coherence_s * (self.layer_multiplier ** self.layers)

    def layer_radii_m(self) -> Tuple[float, ...]:
        return tuple(self.initial_radius_m * (self.push_in_ratio ** i) for i in range(self.layers + 1))

    def survival_probability(self, hold_time_s: float) -> float:
        t_coh = self.coherence_time_s()
        if t_coh <= 0:
            return 0.0
        return math.exp(-max(0.0, hold_time_s) / t_coh)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "layers": self.layers,
            "base_coherence_s": self.base_coherence_s,
            "layer_multiplier": self.layer_multiplier,
            "coherence_time_s": self.coherence_time_s(),
            "layer_radii_m": list(self.layer_radii_m()),
        }


@dataclass(frozen=True)
class LatencyBudget:
    """Explicit 6-term overhead decomposition for SpectreNet v2's added-latency metric."""

    label: str
    direct_distance_km: float
    medium: str
    medium_velocity_c: float
    effective_path_km: float
    t_handshake_s: float = 0.0   # 0 RTT via pre-shared entanglement / pre-established keys
    t_retrans_s: float = 0.0     # 0 via FEC + counter-circulating noise cancellation (no ARQ)
    t_queue_s: float = 0.0       # minimized via cut-through switching at figure-8 crossings
    t_proc_s: float = 0.0        # frame decode + R_z(-2*phi) correction
    notes: str = ""

    @property
    def light_time_s(self) -> float:
        return self.direct_distance_km / SPEED_OF_LIGHT_KM_S

    @property
    def t_medium_s(self) -> float:
        if not (0.0 < self.medium_velocity_c <= 1.0):
            raise ValueError("medium_velocity_c must be in (0, 1]")
        v_km_s = SPEED_OF_LIGHT_KM_S * self.medium_velocity_c
        return max(0.0, self.direct_distance_km * (1.0 / v_km_s - 1.0 / SPEED_OF_LIGHT_KM_S))

    @property
    def t_path_s(self) -> float:
        v_km_s = SPEED_OF_LIGHT_KM_S * self.medium_velocity_c
        extra_km = max(0.0, self.effective_path_km - self.direct_distance_km)
        return extra_km / v_km_s

    @property
    def added_latency_s(self) -> float:
        return (
            self.t_handshake_s
            + self.t_retrans_s
            + self.t_queue_s
            + self.t_proc_s
            + self.t_medium_s
            + self.t_path_s
        )

    @property
    def total_latency_s(self) -> float:
        return self.light_time_s + self.added_latency_s

    @property
    def stretch_factor(self) -> float:
        if self.light_time_s <= 0.0:
            return 1.0
        return self.total_latency_s / self.light_time_s

    def to_dict(self) -> Dict[str, Any]:
        return {
            "label": self.label,
            "direct_distance_km": self.direct_distance_km,
            "effective_path_km": self.effective_path_km,
            "medium": self.medium,
            "medium_velocity_c": self.medium_velocity_c,
            "light_time_s": self.light_time_s,
            "t_handshake_s": self.t_handshake_s,
            "t_retrans_s": self.t_retrans_s,
            "t_queue_s": self.t_queue_s,
            "t_proc_s": self.t_proc_s,
            "t_medium_s": self.t_medium_s,
            "t_path_s": self.t_path_s,
            "added_latency_s": self.added_latency_s,
            "total_latency_s": self.total_latency_s,
            "stretch_factor": self.stretch_factor,
            "no_signaling_bound_respected": self.total_latency_s >= self.light_time_s - 1e-15,
            "notes": self.notes,
        }


def standard_latency_budgets() -> Dict[str, Dict[str, Any]]:
    """Per-link latency budgets for short-range, LAN, and Earth-Moon (baseline vs SpectreNet v2)."""
    budgets = {
        "local_1m_v2": LatencyBudget(
            label="Local 1m Link (SpectreNet v2)",
            direct_distance_km=0.001,  # 1 m
            medium="hollow_core_fiber",
            medium_velocity_c=0.997,
            effective_path_km=0.001,
            t_handshake_s=0.0,
            t_retrans_s=0.0,
            t_queue_s=0.000005,   # 5 us cut-through
            t_proc_s=0.000035,    # 35 us ChaCha20-Poly1305 + framing
            notes="Pre-established session (0 RTT), no ARQ.",
        ),
        "lan_10m_v2": LatencyBudget(
            label="LAN 10m Cat8/Optical (SpectreNet v2)",
            direct_distance_km=0.010,  # 10 m
            medium="hollow_core_fiber",
            medium_velocity_c=0.997,
            effective_path_km=0.010,
            t_handshake_s=0.0,
            t_retrans_s=0.0,
            t_queue_s=0.000010,   # 10 us cut-through
            t_proc_s=0.000050,    # 50 us AEAD + dispatch
            notes="0-RTT pre-shared keys, FEC, TCP_NODELAY / cut-through.",
        ),
        "earth_moon_conventional_glass_arq": LatencyBudget(
            label="Earth-Moon Conventional (Silica-equivalent + 1-RTT TLS + ARQ)",
            direct_distance_km=EARTH_MOON_MEAN_KM,
            medium="silica_glass",
            medium_velocity_c=0.68,
            effective_path_km=EARTH_MOON_MEAN_KM * 1.05,
            t_handshake_s=2.0 * (EARTH_MOON_MEAN_KM / SPEED_OF_LIGHT_KM_S),  # 1 RTT handshake
            t_retrans_s=0.20 * 2.0 * (EARTH_MOON_MEAN_KM / SPEED_OF_LIGHT_KM_S),  # 20% ARQ expected
            t_queue_s=0.025,
            t_proc_s=0.005,
            notes="Reference baseline showing why conventional handshakes/ARQ/glass blow up latency.",
        ),
        "earth_moon_spectrenet_v2_throat_link": LatencyBudget(
            label="Earth-Moon Figure-8 Throat Link Model (SpectreNet v2)",
            direct_distance_km=EARTH_MOON_MEAN_KM,
            medium="vacuum",
            medium_velocity_c=1.0,
            effective_path_km=EARTH_MOON_MEAN_KM,  # direct twist-steered classical 2-bit beam
            t_handshake_s=0.0,    # pre-shared entanglement in nested throat spheres = 0 RTT
            t_retrans_s=0.0,      # FEC + counter-circulating common-mode cancellation = 0 ARQ
            t_queue_s=0.000050,   # 50 us cut-through entanglement-swap crossing
            t_proc_s=0.000150,    # 150 us Bell measurement + R_z(-2*phi) correction
            notes="Model (not a demonstrated device): vacuum 1.0c, 0-RTT pre-shared throats, FEC, cut-through. Strictly >= 1.282220 s.",
        ),
    }
    return {k: v.to_dict() for k, v in budgets.items()}


@dataclass(frozen=True)
class LinkMetrics:
    geometry_name: str
    model_status: str  # "EXACT_METRIC" | "MODEL_NOT_DEMONSTRATED_DEVICE" | "OWNER_EQUATION"
    direct_distance_km: float
    effective_path_km: float
    one_way_light_time_s: float
    round_trip_light_time_s: float
    added_latency_s: float
    total_latency_s: float
    stretch_factor: float
    twist_rad: float
    pair_phase_2phi_rad: float
    phase_correction_rad: float
    repeater_hops: int
    no_signaling_bound_respected: bool
    latency_budget: Optional[Dict[str, Any]] = None
    throat_endpoint: Optional[Dict[str, Any]] = None
    waypoints_3d: Tuple[Tuple[float, float, float], ...] = ()
    notes: str = ""

    def to_dict(self) -> Dict[str, Any]:
        return {
            "geometry_name": self.geometry_name,
            "model_status": self.model_status,
            "direct_distance_km": self.direct_distance_km,
            "effective_path_km": self.effective_path_km,
            "one_way_light_time_s": self.one_way_light_time_s,
            "round_trip_light_time_s": self.round_trip_light_time_s,
            "added_latency_s": self.added_latency_s,
            "total_latency_s": self.total_latency_s,
            "stretch_factor": self.stretch_factor,
            "twist_rad": self.twist_rad,
            "pair_phase_2phi_rad": self.pair_phase_2phi_rad,
            "phase_correction_rad": self.phase_correction_rad,
            "repeater_hops": self.repeater_hops,
            "no_signaling_bound_respected": self.no_signaling_bound_respected,
            "latency_budget": self.latency_budget,
            "throat_endpoint": self.throat_endpoint,
            "waypoints_count": len(self.waypoints_3d),
            "notes": self.notes,
        }


class RouteGeometry(ABC):
    name: str

    @abstractmethod
    def compute_link(
        self,
        src: Sequence[float],
        dst: Sequence[float],
        **params: Any,
    ) -> LinkMetrics:
        raise NotImplementedError


class EuclideanRouteGeometry(RouteGeometry):
    name = "euclidean"

    def compute_link(
        self,
        src: Sequence[float],
        dst: Sequence[float],
        *,
        medium: str = "hollow_core_fiber",
        t_proc_s: float = 0.000050,
        t_queue_s: float = 0.000010,
        **params: Any,
    ) -> LinkMetrics:
        if len(src) != len(dst):
            raise ValueError("dimension mismatch")
        d_km = math.sqrt(sum((a - b) ** 2 for a, b in zip(src, dst)))
        v_c = MEDIUM_VELOCITY_FRACTION.get(medium, 1.0)
        budget = LatencyBudget(
            label="Euclidean Direct",
            direct_distance_km=d_km,
            medium=medium,
            medium_velocity_c=v_c,
            effective_path_km=d_km,
            t_queue_s=t_queue_s,
            t_proc_s=t_proc_s,
        )
        return LinkMetrics(
            geometry_name=self.name,
            model_status="EXACT_METRIC",
            direct_distance_km=d_km,
            effective_path_km=d_km,
            one_way_light_time_s=budget.light_time_s,
            round_trip_light_time_s=2.0 * budget.total_latency_s,
            added_latency_s=budget.added_latency_s,
            total_latency_s=budget.total_latency_s,
            stretch_factor=budget.stretch_factor,
            twist_rad=0.0,
            pair_phase_2phi_rad=0.0,
            phase_correction_rad=0.0,
            repeater_hops=0,
            no_signaling_bound_respected=budget.total_latency_s >= budget.light_time_s - 1e-15,
            latency_budget=budget.to_dict(),
            notes="Direct Euclidean metric for local/terrestrial links.",
        )


class HyperbolicRouteGeometry(RouteGeometry):
    """Poincare ball metric."""

    name = "hyperbolic"

    def __init__(self, curvature_factor: float = 1.0, scale_km: float = 1.0):
        self.curvature_factor = curvature_factor
        self.scale_km = scale_km

    def compute_link(
        self,
        src: Sequence[float],
        dst: Sequence[float],
        **params: Any,
    ) -> LinkMetrics:
        if len(src) != len(dst):
            raise ValueError("dimension mismatch")
        e2 = sum((a - b) ** 2 for a, b in zip(src, dst))
        ra2 = sum(a * a for a in src)
        rb2 = sum(b * b for b in dst)
        denom = (1.0 - ra2) * (1.0 - rb2)
        if denom <= 0:
            raise ValueError("Poincare ball points must satisfy ||x|| < 1")
        cosh_d = max(1.0, 1.0 + (2.0 * e2) / denom)
        d_hyp = math.acosh(cosh_d) * self.curvature_factor * self.scale_km
        d_direct = math.sqrt(e2) * self.scale_km
        eff = max(d_direct, d_hyp)
        budget = LatencyBudget(
            label="Hyperbolic Poincare",
            direct_distance_km=d_direct,
            medium="vacuum",
            medium_velocity_c=1.0,
            effective_path_km=eff,
        )
        return LinkMetrics(
            geometry_name=self.name,
            model_status="EXACT_METRIC",
            direct_distance_km=d_direct,
            effective_path_km=eff,
            one_way_light_time_s=budget.light_time_s,
            round_trip_light_time_s=2.0 * budget.total_latency_s,
            added_latency_s=budget.added_latency_s,
            total_latency_s=budget.total_latency_s,
            stretch_factor=budget.stretch_factor,
            twist_rad=0.0,
            pair_phase_2phi_rad=0.0,
            phase_correction_rad=0.0,
            repeater_hops=0,
            no_signaling_bound_respected=budget.total_latency_s >= budget.light_time_s - 1e-15,
            latency_budget=budget.to_dict(),
            notes="Poincare-ball hyperbolic routing distance.",
        )


CustomFigure8Equation = Callable[[float, float, float], Tuple[float, float, float]]


def apply_teleport_law(
    psi_in: Tuple[complex, complex],
    phi_rad: float,
    pauli_m: str = "I",
    correction_phi_rad: Optional[float] = None,
) -> Tuple[complex, complex]:
    """Model teleport law: |psi_out> = sigma_m R_z(2*phi) |psi_in>, corrected by R_z(-2*phi_hat) sigma_m^dag.

    R_z(theta) = diag(exp(-i*theta/2), exp(+i*theta/2)), so R_z(2*phi) = diag(exp(-i*phi), exp(+i*phi)).
    Pauli recovery uses the 2 classical Bell-measurement bits (I, X, Y, Z).
    """
    a, b = complex(psi_in[0]), complex(psi_in[1])
    norm = math.sqrt(abs(a) ** 2 + abs(b) ** 2)
    if norm == 0.0:
        raise ValueError("zero state vector")
    a, b = a / norm, b / norm

    # Apply R_z(2*phi)
    e_neg = cmath.exp(-1j * phi_rad)
    e_pos = cmath.exp(1j * phi_rad)
    a1, b1 = e_neg * a, e_pos * b

    # Apply Pauli sigma_m from Bell measurement (00->I, 01->X, 10->Z, 11->Y)
    def _pauli(code: str, x: complex, y: complex) -> Tuple[complex, complex]:
        if code == "I":
            return (x, y)
        if code == "X":
            return (y, x)
        if code == "Z":
            return (x, -y)
        if code == "Y":
            return (-1j * y, 1j * x)
        raise ValueError(f"unknown Pauli code: {code}")

    a2, b2 = _pauli(pauli_m, a1, b1)
    if correction_phi_rad is None:
        return (a2, b2)

    # Receiver applies sigma_m^dag (Pauli matrices are Hermitian/involutory) then R_z(-2*phi_hat)
    a3, b3 = _pauli(pauli_m, a2, b2)
    c_pos = cmath.exp(1j * correction_phi_rad)
    c_neg = cmath.exp(-1j * correction_phi_rad)
    return (c_pos * a3, c_neg * b3)


def state_fidelity(psi_a: Tuple[complex, complex], psi_b: Tuple[complex, complex]) -> float:
    """Pure-state fidelity |<psi_a | psi_b>|^2."""
    inner = psi_a[0].conjugate() * psi_b[0] + psi_a[1].conjugate() * psi_b[1]
    return float(min(1.0, max(0.0, abs(inner) ** 2)))


def counter_circulating_readout(differential_signal: float, common_mode_noise: float) -> Tuple[float, float, float]:
    """Model counter-circulating figure-8 lobes:
    lobe_plus  = +differential_signal + common_mode_noise
    lobe_minus = -differential_signal + common_mode_noise
    combined   = lobe_plus - lobe_minus = 2 * differential_signal (common-mode noise cancels exactly).
    """
    lobe_plus = differential_signal + common_mode_noise
    lobe_minus = -differential_signal + common_mode_noise
    combined = lobe_plus - lobe_minus
    return lobe_plus, lobe_minus, combined


class Figure8ThroatLinkModel(RouteGeometry):
    """Core SpectreNet v2 Route Model: Figure-8 Throat Link (MODEL — NOT A DEMONSTRATED DEVICE).

    - Endpoints: nested throat spheres (layered decoherence shielding, quantum memory per half-pair).
    - Link: counter-circulating figure-8 lobes (common-mode phase noise cancels, differential doubles).
    - Crossing: entanglement-swapping repeater node (chaining k links = repeater network).
    - Twist: phase 2*phi for frame calibration / steering; corrected by R_z(-2*phi).
    - Channel: throats + 2 classical bits; c = 299,792.458 km/s.
    """

    name = "figure8_throat_link"

    def __init__(
        self,
        throat: Optional[NestedThroatSphere] = None,
        custom_equation: Optional[CustomFigure8Equation] = None,
    ):
        self.throat = throat or NestedThroatSphere()
        self._custom_equation = custom_equation

    def register_custom_equation(self, fn: CustomFigure8Equation) -> None:
        self._custom_equation = fn

    def sample_curve(
        self,
        semi_axis_km: float,
        twist_rad: float = 0.0,
        samples: int = 128,
    ) -> Tuple[Tuple[float, float, float], ...]:
        if semi_axis_km <= 0:
            raise ValueError("semi_axis_km must be positive")
        if samples < 8:
            raise ValueError("samples must be >= 8")
        pts: List[Tuple[float, float, float]] = []
        for i in range(samples + 1):
            t = (2.0 * math.pi * i) / samples
            if self._custom_equation is not None:
                pt = self._custom_equation(t, semi_axis_km, twist_rad)
            else:
                st = math.sin(t)
                ct = math.cos(t)
                lobe = semi_axis_km * st * ct
                phi = twist_rad * st
                pt = (semi_axis_km * ct, lobe * math.cos(phi), lobe * math.sin(phi))
            pts.append((float(pt[0]), float(pt[1]), float(pt[2])))
        return tuple(pts)

    def compute_link(
        self,
        src: Sequence[float],
        dst: Sequence[float],
        *,
        twist_rad: float = 0.0,
        repeater_hops: int = 1,
        medium: str = "vacuum",
        t_handshake_s: float = 0.0,
        t_retrans_s: float = 0.0,
        t_queue_per_hop_s: float = 0.000050,
        t_proc_s: float = 0.000150,
        direct_classical_beam: bool = True,
        samples: int = 128,
        **params: Any,
    ) -> LinkMetrics:
        if len(src) != len(dst):
            raise ValueError("dimension mismatch")
        if repeater_hops < 0:
            raise ValueError("repeater_hops must be >= 0")
        direct_km = math.sqrt(sum((a - b) ** 2 for a, b in zip(src, dst)))
        v_c = MEDIUM_VELOCITY_FRACTION.get(medium, 1.0)
        pts = self.sample_curve(direct_km / 2.0, twist_rad=twist_rad, samples=samples) if direct_km > 0 else ()
        if direct_classical_beam or direct_km == 0.0:
            effective_km = direct_km
        else:
            # Arc length of half the figure-8 loop if classical beam follows the curved lobe
            arc = sum(
                math.sqrt((q[0] - p[0]) ** 2 + (q[1] - p[1]) ** 2 + (q[2] - p[2]) ** 2)
                for p, q in zip(pts, pts[1:])
            )
            effective_km = max(direct_km, arc / 2.0)

        budget = LatencyBudget(
            label=f"Figure-8 Throat Link ({repeater_hops} crossing(s), {medium})",
            direct_distance_km=direct_km,
            medium=medium,
            medium_velocity_c=v_c,
            effective_path_km=effective_km,
            t_handshake_s=t_handshake_s,
            t_retrans_s=t_retrans_s,
            t_queue_s=repeater_hops * t_queue_per_hop_s,
            t_proc_s=t_proc_s,
            notes="Pre-shared throat entanglement (0 RTT), FEC + counter-circulating noise cancellation (0 ARQ), cut-through crossing.",
        )
        pair_phase = 2.0 * twist_rad
        return LinkMetrics(
            geometry_name=self.name,
            model_status="MODEL_NOT_DEMONSTRATED_DEVICE" if self._custom_equation is None else "OWNER_EQUATION",
            direct_distance_km=direct_km,
            effective_path_km=effective_km,
            one_way_light_time_s=budget.light_time_s,
            round_trip_light_time_s=2.0 * budget.total_latency_s,
            added_latency_s=budget.added_latency_s,
            total_latency_s=budget.total_latency_s,
            stretch_factor=budget.stretch_factor,
            twist_rad=twist_rad,
            pair_phase_2phi_rad=pair_phase,
            phase_correction_rad=-pair_phase,
            repeater_hops=repeater_hops,
            no_signaling_bound_respected=(budget.total_latency_s >= budget.light_time_s - 1e-15),
            latency_budget=budget.to_dict(),
            throat_endpoint=self.throat.to_dict(),
            waypoints_3d=pts,
            notes=(
                "Figure-8 throat link model (NOT a demonstrated physical device). "
                "Teleport law: |psi_out> = sigma_m R_z(2*phi)|psi_in>, corrected by R_z(-2*phi). "
                "Total latency is at least the light-time floor."
            ),
        )

    def cislunar_earth_moon(
        self,
        distance_km: float = EARTH_MOON_MEAN_KM,
        twist_rad: float = math.pi / 4.0,
        repeater_hops: int = 1,
    ) -> LinkMetrics:
        return self.compute_link(
            (0.0, 0.0, 0.0),
            (distance_km, 0.0, 0.0),
            twist_rad=twist_rad,
            repeater_hops=repeater_hops,
            medium="vacuum",
        )


def simulate_figure8_throat_link(
    twist_errors_rad: Sequence[float] = (0.0, 0.05, 0.1, 0.25, 0.5, math.pi / 4.0, math.pi / 2.0),
    common_mode_noise_samples: Sequence[float] = (0.0, 0.15, -0.42, 1.37, -2.5),
    differential_signal: float = 0.5,
    throat_layers: Sequence[int] = (0, 1, 2, 4, 6),
    hold_time_s: float = 1.282220,
) -> Dict[str, Any]:
    """Run deterministic simulation of the Figure-8 Throat Link model:
    1. Teleportation state fidelity vs twist calibration error epsilon = phi_hat - phi.
    2. Counter-circulating common-mode phase noise cancellation vs co-circulating baseline.
    3. Nested throat sphere decoherence shielding vs layer count at Earth-Moon hold time (1.282 s).
    """
    psi_plus = (1.0 / math.sqrt(2.0), 1.0 / math.sqrt(2.0))
    phi_true = 0.73

    fidelity_sweep = []
    for eps in twist_errors_rad:
        psi_rec = apply_teleport_law(psi_plus, phi_rad=phi_true, pauli_m="Y", correction_phi_rad=phi_true + eps)
        f_sim = state_fidelity(psi_plus, psi_rec)
        f_analytic = math.cos(eps) ** 2
        fidelity_sweep.append({
            "twist_error_rad": eps,
            "simulated_fidelity": f_sim,
            "analytic_cos2_eps": f_analytic,
            "abs_diff": abs(f_sim - f_analytic),
        })

    noise_cancellation = []
    for cm in common_mode_noise_samples:
        lp, lm, combined = counter_circulating_readout(differential_signal, cm)
        co_circ = (differential_signal + cm) + (differential_signal + cm)
        noise_cancellation.append({
            "common_mode_noise": cm,
            "counter_circulating_combined": combined,
            "expected_2x_signal": 2.0 * differential_signal,
            "residual_noise": abs(combined - 2.0 * differential_signal),
            "co_circulating_corrupted": co_circ,
        })

    throat_scaling = []
    for n in throat_layers:
        sphere = NestedThroatSphere(layers=n)
        throat_scaling.append({
            "layers": n,
            "coherence_time_s": sphere.coherence_time_s(),
            "survival_at_cislunar_1_28s": sphere.survival_probability(hold_time_s),
        })

    return {
        "model_status": "MODEL_NOT_DEMONSTRATED_DEVICE",
        "fidelity_vs_twist_error": fidelity_sweep,
        "common_mode_noise_cancellation": noise_cancellation,
        "nested_throat_coherence_scaling": throat_scaling,
        "latency_budgets": standard_latency_budgets(),
    }


# Backwards-compatible alias
Figure8TwistedLemniscateModel = Figure8ThroatLinkModel


class RouteGeometryRegistry:
    """Registry of pluggable route-geometry models (default core: figure8_throat_link)."""

    def __init__(self) -> None:
        self._models: Dict[str, RouteGeometry] = {}
        self.register(Figure8ThroatLinkModel())
        self.register(EuclideanRouteGeometry())
        self.register(HyperbolicRouteGeometry())

    def register(self, model: RouteGeometry) -> None:
        self._models[model.name] = model

    def get(self, name: str) -> RouteGeometry:
        if name not in self._models:
            raise KeyError(f"Unknown route geometry: {name}")
        return self._models[name]

    def list_names(self) -> List[str]:
        return sorted(self._models.keys())


# ============================================================
# Twisted-Pair & Gradiometer Cancellation Extensions
# ============================================================

def lobe_imbalance_pickup(uniform_field: float, area_imbalance_eps: float) -> float:
    """(a) Residual pickup from lobe-area imbalance epsilon: proportional to epsilon * B_0.
    Balance trimming drives epsilon -> 0.
    """
    return float(area_imbalance_eps * uniform_field)


def alternating_lobe_chain_pickup(
    n_lobes: int,
    uniform_field: float,
    linear_gradient: float = 0.0,
    lobe_spacing: float = 1.0,
    weights: Optional[Sequence[float]] = None,
) -> float:
    """(b) Chain of N alternating-sign lobes (8-8-8 twisted pair / gradiometer):
    - Default alternating weights (+1, -1, +1, -1, ...) cancel uniform_field for any even N >= 2.
    - 2nd-order gradiometer weights (+1, -2, +1) or 4-lobe (+1, -1, -1, +1) cancel BOTH
      uniform_field AND linear_gradient identically.
    """
    if n_lobes < 1:
        raise ValueError("n_lobes must be >= 1")
    w = list(weights) if weights is not None else [1.0 if i % 2 == 0 else -1.0 for i in range(n_lobes)]
    if len(w) != n_lobes:
        raise ValueError("weights length must equal n_lobes")
    total = 0.0
    for i, wi in enumerate(w):
        field_i = uniform_field + linear_gradient * (i * lobe_spacing)
        total += wi * field_i
    return float(total)


def crossing_coupling(angle_deg: float, vertical_offset: float, ref_scale: float = 1.0) -> float:
    """(c) Mutual coupling at a figure-8 crossing:
    kappa(theta, dz) = |cos(theta)| / (1 + (dz / d0)^2).
    Minimized (= 0) at 90 degrees plus vertical offset dz > 0.
    """
    if ref_scale <= 0:
        raise ValueError("ref_scale must be > 0")
    theta_rad = math.radians(angle_deg)
    return float(abs(math.cos(theta_rad)) / (1.0 + (vertical_offset / ref_scale) ** 2))
