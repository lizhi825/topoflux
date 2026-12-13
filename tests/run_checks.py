# -*- coding: utf-8 -*-
"""使用标准库 unittest 的独立核验入口。"""
import unittest

from test_core import (test_fixed_and_forbidden_regions_remain_fixed,
                       test_projected_volume_is_exact_after_update,
                       test_small_coupled_run_has_finite_fields)
from test_sensitivities import (
    test_structural_sensitivity_matches_finite_difference,
    test_thermal_sensitivity_includes_exposure_coupling,
)


class CoreChecks(unittest.TestCase):
    def test_small_coupled_run_has_finite_fields(self):
        test_small_coupled_run_has_finite_fields()

    def test_fixed_and_forbidden_regions_remain_fixed(self):
        test_fixed_and_forbidden_regions_remain_fixed()

    def test_projected_volume_is_exact_after_update(self):
        test_projected_volume_is_exact_after_update()

    def test_structural_sensitivity_matches_finite_difference(self):
        test_structural_sensitivity_matches_finite_difference()

    def test_thermal_sensitivity_includes_exposure_coupling(self):
        test_thermal_sensitivity_includes_exposure_coupling()


if __name__ == "__main__":
    unittest.main(verbosity=2)
