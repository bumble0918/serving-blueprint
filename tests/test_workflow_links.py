import unittest
from pathlib import Path

ALL_SCENARIOS = (
    "model-generation",
    "model-adaption",
    "backend-migration",
    "existing-deployment",
    "serving-optimization",
    "runtime-diagnosis",
    "compatibility-upgrade",
    "reference-comparison",
    "delivery-regression",
)

CORE_E2E_SCENARIOS = (
    "model-generation",
    "model-adaption",
    "serving-optimization",
)


class WorkflowTests(unittest.TestCase):
    def test_scenario_workflows_exist(self):
        root = Path(__file__).parents[1] / "scenarios"
        for name in ALL_SCENARIOS:
            self.assertTrue((root / name / "README.md").is_file(), f"Missing README.md for {name}")
            self.assertTrue((root / name / "workflow.md").is_file(), f"Missing workflow.md for {name}")

    def test_core_e2e_scenarios_have_input_spec_and_goal(self):
        root = Path(__file__).parents[1] / "scenarios"
        for name in CORE_E2E_SCENARIOS:
            self.assertTrue((root / name / "input_spec.yaml").is_file(), f"Missing input_spec.yaml for {name}")
            self.assertTrue((root / name / "goal.md").is_file(), f"Missing goal.md for {name}")


if __name__ == "__main__":
    unittest.main()
