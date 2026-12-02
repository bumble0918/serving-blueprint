import unittest
from pathlib import Path

from scripts.evidence import load_spec

ROOT = Path(__file__).resolve().parents[1]


class ServingSpecTests(unittest.TestCase):
    def test_core_scenario_templates_load_with_required_fields(self):
        for scenario in ("model-generation", "model-adaption", "serving-optimization"):
            spec_path = ROOT / "scenarios" / scenario / "input_spec.yaml"
            spec = load_spec(spec_path)
            self.assertEqual(spec["task"]["scenario"], scenario)
            self.assertIn("model_root", spec["model"])
            self.assertIn("pypto_env_script", spec["deployment"])
            self.assertIn("device_assignment", spec["deployment"])

    def test_model_adaption_template_contains_env_and_existing_model_fields(self):
        spec = load_spec(ROOT / "scenarios/model-adaption/input_spec.yaml")
        for key in ("cann_version", "cann_install_path", "pypto_source_root", "pypto_revision", "pto_isa_root"):
            self.assertIn(key, spec["environment"])
        for key in ("source_root", "source_revision"):
            self.assertIn(key, spec["existing_model"])
        self.assertIn("report_path", spec["delivery"])
        self.assertNotIn("workload", spec)
        self.assertNotIn("performance", spec)
        self.assertNotIn("accuracy", spec)

    def test_generation_and_optimization_templates_contain_benchmark_fields(self):
        for scenario in ("model-generation", "serving-optimization"):
            spec = load_spec(ROOT / "scenarios" / scenario / "input_spec.yaml")
            self.assertIn("performance_cases", spec["workload"])
        gen_spec = load_spec(ROOT / "scenarios/model-generation/input_spec.yaml")
        self.assertNotIn("existing_service", gen_spec)
        opt_spec = load_spec(ROOT / "scenarios/serving-optimization/input_spec.yaml")
        self.assertIn("existing_service", opt_spec)


if __name__ == "__main__":
    unittest.main()
