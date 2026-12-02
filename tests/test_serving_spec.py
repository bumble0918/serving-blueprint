import unittest
from pathlib import Path


class ServingSpecTests(unittest.TestCase):
    def test_template_contains_external_runtime_and_model_inputs(self):
        text = Path(__file__).parents[1].joinpath("serving_spec.yaml").read_text()
        for field in ("model_root", "pypto_env_script", "device_assignment", "performance_cases"):
            self.assertIn(field, text)


if __name__ == "__main__":
    unittest.main()
