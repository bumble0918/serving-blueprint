import unittest
from pathlib import Path

from scripts.evidence import load_spec
from validation.performance.compare_performance import performance_points
from validation.preflight import check_spec_preflight
from validation.serving.common import feature_set
from validation.targets import resolve_target_config

ROOT = Path(__file__).resolve().parents[1]

EXPECTED_TARGETS = {
    "model-incubation": ("standalone_artifact", "flexible", False),
    "model-integration": ("pypto_serving_integrated", "flexible", False),
    "graduation": ("graduation_compare", "flexible", False),
    "serving-optimization": ("standalone_artifact", "flexible", False),
}


class ServingSpecTests(unittest.TestCase):
    def test_core_scenario_specs_pass_preflight_and_target_resolution(self):
        for scenario, (target_type, profile, check_cli) in EXPECTED_TARGETS.items():
            spec_path = ROOT / "scenarios" / scenario / "input_spec.yaml"
            preflight = check_spec_preflight(spec_path)
            self.assertEqual(preflight["schema"], 2)
            self.assertEqual(preflight["scenario"], scenario)

            spec = load_spec(spec_path)
            resolved = resolve_target_config(spec)
            self.assertEqual(resolved["type"], target_type)
            self.assertEqual(resolved["packaging_profile"], profile)
            self.assertEqual(resolved["check_cli_flags"], check_cli)
            self.assertEqual(preflight["target"], resolved)

            required, _, _ = feature_set(spec)
            self.assertTrue(required)

            if isinstance(spec.get("workload"), dict) and spec["workload"].get("performance_cases"):
                self.assertTrue(performance_points(spec))

    def test_optimization_spec_defines_existing_service(self):
        spec = load_spec(ROOT / "scenarios/serving-optimization/input_spec.yaml")
        self.assertIn("existing_service", spec)
        self.assertIn("performance_cases", spec["workload"])


if __name__ == "__main__":
    unittest.main()
