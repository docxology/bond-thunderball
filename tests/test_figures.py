"""Tests for figure generation and the main rendering orchestrator."""

from __future__ import annotations

import os
from pathlib import Path
from typing import Any

import pytest

from thunderball.dive_planner import BuhlmannModel
from thunderball.figures import (
    plot_convoy_screen,
    plot_drift_geometry,
    plot_ndl_curve,
    plot_submersible_range,
    plot_transmission_loss,
    render_all_figures,
)

PROJECT_ROOT = Path(__file__).resolve().parent


def test_plot_ndl_curve_writes_png(tmp_path) -> None:
    out = tmp_path / "figures"
    path = plot_ndl_curve(figures_out=str(out))
    assert os.path.exists(path)
    assert path.endswith(".png")
    assert os.path.getsize(path) > 0


def test_plot_convoy_screen_writes_png(tmp_path) -> None:
    out = tmp_path / "figures"
    path = plot_convoy_screen((0.0, 45.0, 90.0, 180.0), 30.0, figures_out=str(out))
    assert os.path.exists(path)
    assert os.path.getsize(path) > 0


def test_plot_submersible_range_writes_png(tmp_path) -> None:
    out = tmp_path / "figures"
    path = plot_submersible_range(400.0, 0.035, 2.0, figures_out=str(out))
    assert os.path.exists(path)
    assert os.path.getsize(path) > 0


def test_plot_transmission_loss_writes_png(tmp_path) -> None:
    out = tmp_path / "figures"
    path = plot_transmission_loss(f_khz=10.0, figures_out=str(out))
    assert os.path.exists(path)
    assert os.path.getsize(path) > 0


def test_plot_drift_geometry_writes_png(tmp_path) -> None:
    out = tmp_path / "figures"
    path = plot_drift_geometry(
        set_deg=90.0, drift_knots=0.8, duration_h=0.41, figures_out=str(out)
    )
    assert os.path.exists(path)
    assert os.path.getsize(path) > 0


def test_render_all_figures_returns_five_paths(tmp_path) -> None:
    paths = render_all_figures(figures_out=str(tmp_path / "figures"))
    assert len(paths) == 5
    for path in paths:
        assert os.path.exists(path)


def test_convoy_screen_figure_depends_on_the_bearings_it_is_given(tmp_path) -> None:
    """Regression: the polar plot once sampled coverage_fraction() one bearing
    at a time, which is constant for any single escort — so the rendered image
    was identical for every screen. Different screens must render differently.
    """
    dense = plot_convoy_screen(
        (0.0, 45.0, 90.0, 135.0, 180.0, 225.0, 270.0, 315.0),
        30.0,
        figures_out=str(tmp_path / "dense"),
    )
    sparse = plot_convoy_screen(
        (0.0, 180.0), 30.0, figures_out=str(tmp_path / "sparse")
    )
    assert Path(dense).read_bytes() != Path(sparse).read_bytes()


def test_drift_geometry_duration_defaults_to_the_domain_bottom_time(
    tmp_path,
) -> None:
    """The default duration must come from the dive math, not a literal — and
    it must be the *planned* bottom time the team actually flies, min(air,
    NDL), not the longer air-budget limit decompression pre-empts."""
    from thunderball.dive_planner import bottom_time_from_air, plan_dive
    from thunderball.figures import _flagship_bottom_hours
    from thunderball.manuscript_variables import load_mission_config

    root = Path(__file__).resolve().parent.parent
    recovery = load_mission_config(root)["mission"]["recovery"]
    capacity_l = float(recovery["cylinder_capacity_l"])
    fill_bar = float(recovery["fill_pressure_bar"])
    sac_lmin = float(recovery["sac_rate_lmin"])
    depth_m = float(recovery["depth_m"])
    plan = plan_dive(
        depth_m=depth_m,
        cylinder_capacity_l=capacity_l,
        fill_pressure_bar=fill_bar,
        sac_rate_lmin=sac_lmin,
    )
    expected = plan.bottom_minutes / 60.0
    assert _flagship_bottom_hours() == expected
    # Decompression binds first here, so the air budget is strictly longer:
    # the two durations are distinguishable and the default is the right one.
    air_hours = bottom_time_from_air(capacity_l * fill_bar, sac_lmin, depth_m) / 60.0
    assert air_hours > expected
    assert 0.1 < expected < 0.3
    # The default path and the explicit path render the same figure.
    default = plot_drift_geometry(figures_out=str(tmp_path / "default"))
    explicit = plot_drift_geometry(
        duration_h=expected, figures_out=str(tmp_path / "explicit")
    )
    assert Path(default).read_bytes() == Path(explicit).read_bytes()


class _StricterModel(BuhlmannModel):
    """ZH-L16A with every surfacing ceiling lowered: strictly shorter NDLs."""

    a_coeff = tuple(a + 0.5 for a in BuhlmannModel.a_coeff)


def test_ndl_curve_depends_on_the_model_it_is_given(tmp_path) -> None:
    """V2 regression: plot_ndl_curve once asserted only that a non-empty PNG
    appeared, so a constant (depth-blind) curve would pass. Two models the
    domain distinguishes must render differently."""
    default = plot_ndl_curve(figures_out=str(tmp_path / "default"))
    stricter = plot_ndl_curve(
        model=_StricterModel(), figures_out=str(tmp_path / "stricter")
    )
    assert Path(default).read_bytes() != Path(stricter).read_bytes()


def test_submersible_range_depends_on_energy(tmp_path) -> None:
    """V2 regression: a range figure that ignored its energy argument would
    render identically for every budget."""
    full = plot_submersible_range(400.0, 0.035, 2.0, figures_out=str(tmp_path / "full"))
    half = plot_submersible_range(200.0, 0.035, 2.0, figures_out=str(tmp_path / "half"))
    assert Path(full).read_bytes() != Path(half).read_bytes()


def test_transmission_loss_depends_on_frequency(tmp_path) -> None:
    """V2 regression: the figure must follow the f_khz argument — Thorp
    absorption differs by orders of magnitude, so identical bytes prove the
    figure ignores its frequency."""
    low = plot_transmission_loss(f_khz=1.0, figures_out=str(tmp_path / "low"))
    high = plot_transmission_loss(f_khz=100.0, figures_out=str(tmp_path / "high"))
    assert Path(low).read_bytes() != Path(high).read_bytes()


def test_figures_flagship_dive_binds_to_config(tmp_path) -> None:
    """Cross-module drift guard: the drift figure's default dive profile must
    come from docs/manuscript/config.yaml and agree with the manuscript's
    planned bottom time, so the figure cannot silently move off the manuscript."""
    from thunderball.dive_planner import plan_dive
    from thunderball.figures import _flagship_bottom_hours
    from thunderball.manuscript_variables import generate_variables, load_mission_config

    PACKAGE_ROOT = Path(__file__).resolve().parent.parent
    recovery = load_mission_config(PACKAGE_ROOT)["mission"]["recovery"]
    plan = plan_dive(
        depth_m=float(recovery["depth_m"]),
        cylinder_capacity_l=float(recovery["cylinder_capacity_l"]),
        fill_pressure_bar=float(recovery["fill_pressure_bar"]),
        sac_rate_lmin=float(recovery["sac_rate_lmin"]),
    )
    assert _flagship_bottom_hours() == plan.bottom_minutes / 60.0
    variables = generate_variables(project_root=PACKAGE_ROOT)
    # RESULT_DIVE_BOTTOM_MIN is rounded to 2 decimals in minutes, so allow a
    # small window around the exact planned bottom time.
    assert _flagship_bottom_hours() == pytest.approx(
        float(variables["RESULT_DIVE_BOTTOM_MIN"]) / 60.0, abs=5e-3
    )


def test_drift_geometry_duration_follows_recovery_config(tmp_path) -> None:
    """Changing mission.recovery in the config passed to render_all_figures
    must change the drift figure (the residual of issue #19)."""
    from copy import deepcopy

    from thunderball.figures import _flagship_bottom_hours
    from thunderball.manuscript_variables import load_mission_config

    root = Path(__file__).resolve().parent.parent
    base = deepcopy(load_mission_config(root))
    changed = deepcopy(base)
    changed["mission"]["recovery"]["depth_m"] = 30.0
    changed["mission"]["recovery"]["sac_rate_lmin"] = 30.0
    assert _flagship_bottom_hours(base) != _flagship_bottom_hours(changed)
    first = plot_drift_geometry(
        set_deg=90.0,
        drift_knots=0.8,
        figures_out=str(tmp_path / "base"),
        config=base,
    )
    second = plot_drift_geometry(
        set_deg=90.0,
        drift_knots=0.8,
        figures_out=str(tmp_path / "changed"),
        config=changed,
    )
    assert Path(first).read_bytes() != Path(second).read_bytes()


def _modified_config() -> dict[str, Any]:
    from copy import deepcopy

    from thunderball.manuscript_variables import load_mission_config

    root = Path(__file__).resolve().parent.parent
    config = deepcopy(load_mission_config(root))
    config["mission"]["screen"]["escort_bearings"] = [0, 60, 120, 180, 240, 300]
    config["mission"]["screen"]["half_angle_deg"] = 20.0
    config["mission"]["submersible"]["energy_kwh"] = 200.0
    config["mission"]["sonar"]["f_khz"] = 5.0
    config["mission"]["sonar"]["sl_db"] = 140.0
    config["mission"]["navigation"]["current_set_deg"] = 10.0
    config["mission"]["recovery"]["depth_m"] = 30.0
    return config


def test_render_all_figures_defaults_follow_config(tmp_path) -> None:
    """Regression: screen, submersible, sonar, and navigation figure inputs
    must come from docs/manuscript/config.yaml, not hardcoded copies."""
    from thunderball.manuscript_variables import load_mission_config

    root = Path(__file__).resolve().parent.parent
    base_config = load_mission_config(root)
    base_paths = render_all_figures(
        figures_out=str(tmp_path / "base"), config=base_config
    )
    changed_paths = render_all_figures(
        figures_out=str(tmp_path / "changed"), config=_modified_config()
    )
    # Convoy screen, submersible range, transmission loss, drift geometry.
    for index in (1, 2, 3, 4):
        assert (
            Path(base_paths[index]).read_bytes()
            != Path(changed_paths[index]).read_bytes()
        )


def test_plot_convoy_screen_default_half_angle_follows_config(tmp_path) -> None:
    from copy import deepcopy

    from thunderball.manuscript_variables import load_mission_config

    root = Path(__file__).resolve().parent.parent
    base = deepcopy(load_mission_config(root))
    changed = deepcopy(base)
    changed["mission"]["screen"]["half_angle_deg"] = 10.0
    first = plot_convoy_screen(
        (0.0, 45.0, 90.0), figures_out=str(tmp_path / "base"), config=base
    )
    second = plot_convoy_screen(
        (0.0, 45.0, 90.0), figures_out=str(tmp_path / "changed"), config=changed
    )
    assert Path(first).read_bytes() != Path(second).read_bytes()


def test_plot_transmission_loss_defaults_follow_config(tmp_path) -> None:
    from copy import deepcopy

    from thunderball.manuscript_variables import load_mission_config

    root = Path(__file__).resolve().parent.parent
    base = deepcopy(load_mission_config(root))
    changed = deepcopy(base)
    changed["mission"]["sonar"]["sl_db"] = 120.0
    first = plot_transmission_loss(figures_out=str(tmp_path / "base"), config=base)
    second = plot_transmission_loss(
        figures_out=str(tmp_path / "changed"), config=changed
    )
    assert Path(first).read_bytes() != Path(second).read_bytes()


def test_plot_drift_geometry_defaults_follow_config(tmp_path) -> None:
    from copy import deepcopy

    from thunderball.manuscript_variables import load_mission_config

    root = Path(__file__).resolve().parent.parent
    base = deepcopy(load_mission_config(root))
    changed = deepcopy(base)
    changed["mission"]["navigation"]["current_set_deg"] = 10.0
    first = plot_drift_geometry(figures_out=str(tmp_path / "base"), config=base)
    second = plot_drift_geometry(figures_out=str(tmp_path / "changed"), config=changed)
    assert Path(first).read_bytes() != Path(second).read_bytes()


def test_render_all_figures_rejects_a_malformed_config(tmp_path) -> None:
    with pytest.raises(TypeError, match="mission.screen"):
        render_all_figures(figures_out=str(tmp_path), config={"mission": {}})
