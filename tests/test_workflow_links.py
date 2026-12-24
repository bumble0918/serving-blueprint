import unittest
from pathlib import Path

CORE_SCENARIOS = (
    "model-incubation",
    "model-integration",
    "graduation",
    "serving-optimization",
)


class WorkflowTests(unittest.TestCase):
    def test_core_scenarios_have_spec_goal_and_workflow(self):
        root = Path(__file__).parents[1] / "scenarios"
        for name in CORE_SCENARIOS:
            scenario_dir = root / name
            self.assertTrue(scenario_dir.is_dir(), f"Missing scenario directory: {name}")
            for required in ("input_spec.yaml", "goal.md", "workflow.md"):
                self.assertTrue((scenario_dir / required).is_file(), f"Missing {required} for {name}")


if __name__ == "__main__":
    unittest.main()
