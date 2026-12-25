"""Figure generation for the DISCO VOLANTE manuscript.

Renders deterministic, publication-style figures for the six domain
concepts into ``output/figures/``:

* :func:`plot_ndl_curve` — no-decompression limit vs. depth (dive planning).
* :func:`plot_convoy_screen` — polar escort-screen coverage (convoy integrity).
* :func:`plot_submersible_range` — range vs. speed trade-off (logistics).
* :func:`plot_transmission_loss` — passive-sonar transmission loss vs. range.
* :func:`plot_drift_geometry` — set-and-drift dead-reckoning geometry.

The single orchestrator :func:`render_all_figures` produces all five and
returns their paths. All curves are evaluated deterministically from the
domain math; there is no randomness.
"""

from __future__ import annotations

import os
from typing import Any

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np

from .convoy_integrity import coverage_fraction, is_bearing_covered
from .current_navigation import drift_vector
from .dive_planner import BuhlmannModel, compute_ndl, plan_dive
from .manuscript_variables import load_mission_config
from .sonar_detection import transmission_loss
from .submersible_logistics import range_nm

__all__ = [
    "plot_convoy_screen",
    "plot_drift_geometry",
    "plot_ndl_curve",
    "plot_submersible_range",
    "plot_transmission_loss",
    "render_all_figures",
]

#: Output directory for figures, relative to the package root.
FIGURES_OUT = "output/figures"


def _out_path(figures_out: str, name: str) -> str:
    os.makedirs(figures_out, exist_ok=True)
    return os.path.join(figures_out, name)


def _resolve_config(config: dict[str, Any] | None) -> dict[str, Any]:
    return config if config is not None else load_mission_config()


def _section(config: dict[str, Any] | None, name: str) -> dict[str, Any]:
    """Return the ``mission.<name>`` mapping from ``config`` (or the file)."""
    mission = _resolve_config(config).get("mission")
    section = mission.get(name) if isinstance(mission, dict) else None
    if not isinstance(section, dict):
        raise TypeError(f"config.yaml mission.{name} section must be a mapping")
    return section


def _flagship_bottom_hours(config: dict[str, Any] | None = None) -> float:
    """Planned bottom time (hours) of the flagship recovery profile.

    ``plan_dive`` flies ``min(air limit, NDL)``, so this is the time the team
    is actually in the water — the decompression limit for this profile, not
    the longer air-budget limit it never gets to fly. The recovery parameters
    come from ``mission.recovery`` in the supplied config (or the committed
    manuscript config when omitted).
    """
    recovery = _section(config, "recovery")
    plan = plan_dive(
        depth_m=float(recovery["depth_m"]),
        cylinder_capacity_l=float(recovery["cylinder_capacity_l"]),
        fill_pressure_bar=float(recovery["fill_pressure_bar"]),
        sac_rate_lmin=float(recovery["sac_rate_lmin"]),
    )
    return plan.bottom_minutes / 60.0


def plot_ndl_curve(
    model: BuhlmannModel | None = None, figures_out: str = FIGURES_OUT
) -> str:
    """Render the no-decompression limit curve over plausible dive depths."""
    model = model or BuhlmannModel()
    depths = np.linspace(8.0, 45.0, 100)
    ndls = np.array([compute_ndl(float(d), model=model) for d in depths])

    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    ax.plot(depths, ndls, color="#0f766e", linewidth=2.0)
    ax.set_xlabel("Depth (m)")
    ax.set_ylabel("No-decompression limit (min)")
    ax.set_title("Bühlmann ZH-L16A no-decompression limit")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = _out_path(figures_out, "ndl_curve.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_convoy_screen(
    bearings: tuple[float, ...],
    half_angle_deg: float | None = None,
    figures_out: str = FIGURES_OUT,
    config: dict[str, Any] | None = None,
) -> str:
    """Render a polar escort-screen coverage rosette for a set of bearings.

    ``half_angle_deg`` defaults to the manuscript config's
    ``mission.screen.half_angle_deg``.

    Each of 360 sample bearings is tested against the *actual* screen with
    :func:`~thunderball.convoy_integrity.is_bearing_covered`, so the filled
    lobes are the sectors these escorts really watch, and any notches are
    genuinely uncovered arcs — a screen whose arcs overlap all the way round
    draws an unbroken ring, which is the correct picture of full coverage.
    Escort bearings are marked on the rim.
    """
    if half_angle_deg is None:
        half_angle_deg = float(_section(config, "screen")["half_angle_deg"])
    fig, ax = plt.subplots(figsize=(5.0, 5.0), subplot_kw={"projection": "polar"})
    samples = np.linspace(0.0, 360.0, 360, endpoint=False)
    radii = np.array(
        [
            1.0 if is_bearing_covered(float(t), bearings, half_angle_deg) else 0.0
            for t in samples
        ]
    )
    # Close the ring: repeat the first sample at 360 deg so the filled lobe has
    # no cosmetic notch at the 0/360 seam.
    samples = np.append(samples, 360.0)
    radii = np.append(radii, radii[0])
    theta = np.deg2rad(samples)
    coverage = coverage_fraction(bearings, half_angle_deg)
    ax.fill_between(theta, 0.0, radii, color="#b45309", alpha=0.30, step="mid")
    ax.plot(theta, radii, color="#b45309", linewidth=1.6, drawstyle="steps-mid")
    ax.plot(
        np.deg2rad(np.asarray(bearings, dtype=float)),
        np.ones(len(bearings)),
        "o",
        color="#1e3a8a",
        markersize=5.0,
        label="escorts",
    )
    ax.set_ylim(0.0, 1.15)
    ax.set_yticks([])
    ax.set_theta_zero_location("N")  # type: ignore[attr-defined]
    ax.set_theta_direction(-1)  # type: ignore[attr-defined]
    ax.set_title(
        f"Escort screen coverage: {coverage * 100:.0f}% of the perimeter\n"
        f"({len(bearings)} escorts, half-angle {half_angle_deg:.0f}°)"
    )
    fig.tight_layout()
    path = _out_path(figures_out, "convoy_screen.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_submersible_range(
    energy_kwh: float,
    drag_coeff: float,
    hotel_kw: float,
    figures_out: str = FIGURES_OUT,
) -> str:
    """Render the submersible range-vs-speed curve and its optimum marker."""
    speeds = np.linspace(1.0, 30.0, 200)
    ranges = np.array(
        [range_nm(energy_kwh, float(v), drag_coeff, hotel_kw) for v in speeds]
    )
    best_i = int(np.argmax(ranges))

    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    ax.plot(speeds, ranges, color="#1e40af", linewidth=2.0)
    ax.plot(
        speeds[best_i],
        ranges[best_i],
        "o",
        color="#dc2626",
        label=f"optimal range {ranges[best_i]:.1f} nm",
    )
    ax.set_xlabel("Speed (knots)")
    ax.set_ylabel("Range (nm)")
    ax.set_title("Submersible range vs. speed (cubic drag + hotel load)")
    ax.legend()
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = _out_path(figures_out, "submersible_range.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_transmission_loss(
    f_khz: float | None = None,
    sl_db: float | None = None,
    nl_db: float | None = None,
    di_db: float | None = None,
    dt_db: float | None = None,
    figures_out: str = FIGURES_OUT,
    config: dict[str, Any] | None = None,
) -> str:
    """Render passive-sonar transmission loss vs. range with the detection
    threshold marked (the crossing is the detection range).

    Omitted sonar parameters default to ``mission.sonar`` in the manuscript
    config, so the threshold line tracks the same scenario as the tokens.
    """
    if (
        f_khz is None
        or sl_db is None
        or nl_db is None
        or di_db is None
        or dt_db is None
    ):
        sonar = _section(config, "sonar")
        f_khz = float(sonar["f_khz"]) if f_khz is None else f_khz
        sl_db = float(sonar["sl_db"]) if sl_db is None else sl_db
        nl_db = float(sonar["nl_db"]) if nl_db is None else nl_db
        di_db = float(sonar["di_db"]) if di_db is None else di_db
        dt_db = float(sonar["dt_db"]) if dt_db is None else dt_db
    ranges = np.linspace(1.0, 60.0, 200)
    tls = np.array([transmission_loss(float(r), f_khz) for r in ranges])
    budget = sl_db - (nl_db - di_db) - dt_db

    fig, ax = plt.subplots(figsize=(6.2, 4.2))
    ax.plot(ranges, tls, color="#7c3aed", linewidth=2.0)
    ax.axhline(budget, color="#dc2626", linestyle="--", linewidth=1.4)
    ax.text(2.0, budget + 2.0, f"detection budget {budget:.0f} dB", color="#dc2626")
    ax.set_xlabel("Range (nm)")
    ax.set_ylabel("Transmission loss (dB)")
    ax.set_title(f"Passive-sonar transmission loss at {f_khz:.1f} kHz (Thorp)")
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = _out_path(figures_out, "transmission_loss.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def plot_drift_geometry(
    set_deg: float | None = None,
    drift_knots: float | None = None,
    duration_h: float | None = None,
    figures_out: str = FIGURES_OUT,
    config: dict[str, Any] | None = None,
) -> str:
    """Render the set-and-drift geometry over the dive's planned bottom time.

    ``set_deg`` and ``drift_knots`` default to ``mission.navigation`` in the
    manuscript config. ``duration_h`` defaults to the flagship profile's
    planned bottom time — ``min(air limit, NDL)`` from ``plan_dive`` —
    computed from the domain core rather than pinned to a literal, so the
    figure moves when the dive parameters move.
    """
    if set_deg is None or drift_knots is None:
        navigation = _section(config, "navigation")
        set_deg = float(navigation["current_set_deg"]) if set_deg is None else set_deg
        drift_knots = (
            float(navigation["current_drift_knots"])
            if drift_knots is None
            else drift_knots
        )
    if duration_h is None:
        duration_h = _flagship_bottom_hours(config)
    cur_e, cur_n = drift_vector(set_deg, drift_knots)
    arrow_e = cur_e * duration_h
    arrow_n = cur_n * duration_h
    drift = float(np.hypot(arrow_e, arrow_n))

    fig, ax = plt.subplots(figsize=(5.6, 5.6))
    ax.arrow(
        0.0,
        0.0,
        arrow_e,
        arrow_n,
        head_width=0.06,
        head_length=0.06,
        fc="#0f766e",
        ec="#0f766e",
    )
    ax.set_xlim(-0.5, 0.5)
    ax.set_ylim(-0.5, 0.5)
    ax.set_aspect("equal")
    ax.set_xlabel("East (nm)")
    ax.set_ylabel("North (nm)")
    ax.set_title(
        f"Set-and-drift over {duration_h:.2f} h (drift {drift:.2f} nm, "
        f"set {set_deg:.0f}°)"
    )
    ax.grid(True, alpha=0.3)
    fig.tight_layout()
    path = _out_path(figures_out, "drift_geometry.png")
    fig.savefig(path, dpi=150)
    plt.close(fig)
    return path


def render_all_figures(
    bearings: tuple[float, ...] | None = None,
    half_angle_deg: float | None = None,
    energy_kwh: float | None = None,
    drag_coeff: float | None = None,
    hotel_kw: float | None = None,
    f_khz: float | None = None,
    figures_out: str = FIGURES_OUT,
    config: dict[str, Any] | None = None,
) -> list[str]:
    """Render every concept figure and return the list of written paths.

    Omitted parameters are read from ``docs/manuscript/config.yaml`` so the
    published figures track the same mission parameters as the manuscript
    tokens. Pass ``config`` to render an alternative parameter set.
    """
    cfg = _resolve_config(config)
    screen = _section(cfg, "screen")
    submersible = _section(cfg, "submersible")
    sonar = _section(cfg, "sonar")
    navigation = _section(cfg, "navigation")
    resolved_bearings = (
        bearings
        if bearings is not None
        else tuple(float(b) for b in screen["escort_bearings"])
    )
    resolved_half_angle = (
        half_angle_deg
        if half_angle_deg is not None
        else float(screen["half_angle_deg"])
    )
    resolved_energy = (
        energy_kwh if energy_kwh is not None else float(submersible["energy_kwh"])
    )
    resolved_drag = (
        drag_coeff if drag_coeff is not None else float(submersible["drag_coeff"])
    )
    resolved_hotel = (
        hotel_kw if hotel_kw is not None else float(submersible["hotel_kw"])
    )
    resolved_f = f_khz if f_khz is not None else float(sonar["f_khz"])
    paths = [
        plot_ndl_curve(figures_out=figures_out),
        plot_convoy_screen(
            resolved_bearings, resolved_half_angle, figures_out=figures_out
        ),
        plot_submersible_range(
            resolved_energy, resolved_drag, resolved_hotel, figures_out=figures_out
        ),
        plot_transmission_loss(
            f_khz=resolved_f,
            sl_db=float(sonar["sl_db"]),
            nl_db=float(sonar["nl_db"]),
            di_db=float(sonar["di_db"]),
            dt_db=float(sonar["dt_db"]),
            figures_out=figures_out,
        ),
        plot_drift_geometry(
            set_deg=float(navigation["current_set_deg"]),
            drift_knots=float(navigation["current_drift_knots"]),
            figures_out=figures_out,
            config=cfg,
        ),
    ]
    return paths
