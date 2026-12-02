import unittest
from pathlib import Path


class WorkflowTests(unittest.TestCase):
    def test_scenario_workflows_exist(self):
        root = Path(__file__).parents[1] / "scenarios"
        for name in ("model-generation", "backend-migration", "existing-deployment", "serving-optimization", "runtime-diagnosis", "compatibility-upgrade", "reference-comparison", "delivery-regression"):
            self.assertTrue((root / name / "workflow.md").is_file())


if __name__ == "__main__":
    unittest.main()
