# -*- coding: utf-8 -*-
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lzh_tos import CoupledOptimizer, TopologyProblem


def test_small_coupled_run_has_finite_fields():
    problem = TopologyProblem.cantilever_hot(nx=12, ny=8, multi_load=True)
    result = CoupledOptimizer(
        problem,
        volume_fraction=0.36,
        filter_radius=1.5,
        iterations=5,
        tolerance=0.0,
    ).run()
    assert result.density.shape == (12, 8)
    assert result.temperature.shape == (13, 9)
    assert result.displacement.shape[0] == 2 * 13 * 9
    assert np.isfinite(result.density).all()
    assert np.isfinite(result.temperature).all()
    assert np.isfinite(result.displacement).all()
    assert 0.0 <= result.density.min() <= result.density.max() <= 1.0
    assert abs(result.metrics["volume_fraction"] - 0.36) < 0.03


def test_projected_volume_is_exact_after_update():
    problem = TopologyProblem.cantilever_hot(nx=16, ny=10, multi_load=False)
    result = CoupledOptimizer(problem, volume_fraction=0.4, iterations=10, tolerance=0.0).run()
    free = problem.design_mask
    assert abs(float(result.density[free].mean()) - 0.4) < 2e-6


def test_fixed_and_forbidden_regions_remain_fixed():
    problem = TopologyProblem.cantilever_hot(nx=12, ny=8, multi_load=False)
    result = CoupledOptimizer(problem, volume_fraction=0.4, iterations=3).run()
    assert np.allclose(result.density[problem.solid_mask], 1.0)
    assert np.allclose(result.density[problem.void_mask], 0.0)
