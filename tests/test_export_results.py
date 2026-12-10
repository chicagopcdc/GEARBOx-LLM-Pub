import sys
import tempfile
import unittest
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

import extract_w_instructor as ex


def _run(value):
    return [{"age_min_exist": "Yes", "age_min": value}, {"sex_exist": "No", "sex": None}]


class ExportResultsTests(unittest.TestCase):
    def export(self, ic_idx, ec_idx, summary_ic=None, summary_ec=None, runs_ic=None, runs_ec=None):
        runs_ic = runs_ic or [_run(1), _run(1)]
        runs_ec = runs_ec or [_run(2), _run(2)]
        s_ic, _, best_ic = ex.summarize_runs(runs_ic)
        s_ec, _, best_ec = ex.summarize_runs(runs_ec)
        with tempfile.TemporaryDirectory() as out:
            ex.export_results(
                s_ic if summary_ic is None else summary_ic,
                s_ec if summary_ec is None else summary_ec,
                ic_idx, ec_idx, best_ic, best_ec, "NCT1", out,
                runs_ic=runs_ic, runs_ec=runs_ec,
            )
            path = next(Path(out).glob("*.xlsx"))
            return pd.read_excel(path, sheet_name=None)

    def test_ic_and_ec_final_outputs_are_both_kept_when_the_same_run_wins(self):
        sheets = self.export(1, 1)
        self.assertEqual(list(sheets), ["Summary", "Final_Output_IC_Run1", "Final_Output_EC_Run1", "All_Runs"])
        self.assertEqual(sheets["Final_Output_IC_Run1"].set_index("Entity").loc["age_min", "Value"], 1)
        self.assertEqual(sheets["Final_Output_EC_Run1"].set_index("Entity").loc["age_min", "Value"], 2)

    def test_every_run_is_in_the_workbook_not_only_the_best(self):
        runs_ic = [_run(1), _run(2), _run(3)]
        runs_ec = [_run(4), _run(5), _run(6)]
        all_runs = self.export(1, 1, runs_ic=runs_ic, runs_ec=runs_ec)["All_Runs"]
        self.assertEqual(sorted(all_runs.Run.unique()), [1, 2, 3])
        age = all_runs[all_runs.Variable == "age_min"].set_index("Run")
        self.assertEqual(list(age.Value_IC), [1, 2, 3])
        self.assertEqual(list(age.Value_EC), [4, 5, 6])

    def test_summary_keeps_entities_found_by_only_one_side(self):
        s_ic, _, _ = ex.summarize_runs([_run(1), _run(1)])
        s_ec, _, _ = ex.summarize_runs([_run(2), _run(2)])
        sheets = self.export(1, 2, s_ic, s_ec[s_ec.Entity != "sex"])
        self.assertIn("sex", set(sheets["Summary"].Entity))


if __name__ == "__main__":
    unittest.main()
