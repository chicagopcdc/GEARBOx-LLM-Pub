import os
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import exec_response_model
import extract_w_instructor as ex

RESPONSE_MODEL = """
from pydantic import BaseModel

class Entity0(BaseModel):
    weight_min_exist: str
    weight_min: int

class Entity1(BaseModel):
    age_max_exist: str
    age_max: int
"""


def _client(response_model, **kwargs):
    if "weight_min" in response_model.model_fields:
        return response_model(weight_min_exist="Yes", weight_min=7.5)
    return response_model(age_max_exist="Yes", age_max=21)


class MultiRunTests(unittest.TestCase):
    def test_entity_without_a_valid_answer_does_not_stop_the_run(self):
        with tempfile.TemporaryDirectory() as tmp:
            Path(tmp, "model.py").write_text(RESPONSE_MODEL)
            env = {
                "RESPONSE_MODEL_OUTPUT_PATH": tmp,
                "OUTPUT_IC_PATH": "model.py",
                "OUTPUT_EC_PATH": "model.py",
                "OUTPUT_MULTIRUN_PATH": tmp,
            }
            with patch.dict(os.environ, env), \
                 patch.object(ex, "N_REPEATS", 1), \
                 patch.object(exec_response_model.time, "sleep"):
                runs_ic, runs_ec = ex.multi_run(("NCT1.txt", "inclusion", "exclusion"), _client)
            summary = pd.read_csv(next(Path(tmp).glob("summary_NCT1_run_1_*.csv")))
        self.assertEqual(runs_ic, [[{}, {"age_max_exist": "Yes", "age_max": 21}]])
        self.assertEqual(runs_ec, runs_ic)
        self.assertEqual(list(summary.Variable), ["age_max"])
        self.assertEqual(list(summary.Value_IC), [21])


if __name__ == "__main__":
    unittest.main()
