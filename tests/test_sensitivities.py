# -*- coding: utf-8 -*-
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from lzh_tos import CoupledOptimizer, TopologyProblem


def _relative_error(analytic, numeric):
    scale = max(abs(analytic), abs(numeric), 1e-9)
    return abs(analytic - numeric) / scale


def test_structural_sensitivity_matches_finite_difference():
    problem = TopologyProblem.cantilever_hot(nx=8, ny=6, multi_load=False, support_width=1)
    solver = CoupledOptimizer(problem, volume_fraction=0.4, filter_radius=1.5, iterations=2)
    rng = np.random.default_rng(7)
    rho = np.where(problem.design_mask, 0.55 + 0.2 * rng.random((8, 6)), 1.0)
    c, grad, _ = solver._structural(rho, penalty=2.0)
    index = np.flatnonzero(problem.design_mask.ravel())[8]
    eps = 2e-6
    rp = rho.copy().ravel()
    rm = rho.copy().ravel()
    rp[index] += eps
    rm[index] -= eps
    cp = solver._structural(rp.reshape(rho.shape), 2.0)[0]
    cm = solver._structural(rm.reshape(rho.shape), 2.0)[0]
    numeric = (cp - cm) / (2 * eps)
    assert c > 0
    assert _relative_error(grad.ravel()[index], numeric) < 2e-4


def test_thermal_sensitivity_includes_exposure_coupling():
    problem = TopologyProblem.cantilever_hot(nx=8, ny=6, multi_load=False, support_width=1)
    problem.thermal_h = 0.0
    solver = CoupledOptimizer(problem, volume_fraction=0.4, filter_radius=1.5, iterations=2)
    rng = np.random.default_rng(9)
    rho = np.where(problem.design_mask, 0.55 + 0.2 * rng.random((8, 6)), 1.0)
    objective, grad, _ = solver._thermal(rho, penalty=2.0)
    index = np.flatnonzero(problem.design_mask.ravel())[12]
    eps = 2e-6
    rp = rho.copy().ravel()
    rm = rho.copy().ravel()
    rp[index] += eps
    rm[index] -= eps
    jp = solver._thermal(rp.reshape(rho.shape), penalty=2.0)[0]
    jm = solver._thermal(rm.reshape(rho.shape), penalty=2.0)[0]
    numeric = (jp - jm) / (2 * eps)
    assert objective > 0
    assert _relative_error(grad.ravel()[index], numeric) < 3e-4
