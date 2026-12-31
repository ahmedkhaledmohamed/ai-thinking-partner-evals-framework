import copy
import json
import unittest
from pathlib import Path

from core.decision_evidence import prepare, score

ROOT = Path(__file__).resolve().parents[1] / "benchmarks" / "decision-evidence"
CASES = json.loads((ROOT / "cases.json").read_text())
GOLD = json.loads((ROOT / "expected.json").read_text())
PROTOCOL = (ROOT / "review-protocol.md").read_text()


def golden_self_test():
    # Plumbing-only fixture, NOT a judge or a model prediction.
    return {
        "suite_id": GOLD["suite_id"],
        "predictions": [
            dict(case_id=a["case_id"], label=a["label"], evidence_refs=a["required_refs"], rationale="Synthetic plumbing self-test")
            for a in GOLD["answers"]
        ],
    }


class EvidenceEvaluationTests(unittest.TestCase):
    def test_prepare_hides_gold_and_kind(self):
        cases = copy.deepcopy(CASES)
        cases["answers"] = GOLD["answers"]
        cases["cases"][0]["expected"] = "supported"
        cases["cases"][0]["evidence"][0]["gold"] = "do not disclose"
        output = prepare(cases, PROTOCOL)
        self.assertEqual(set(output), {"suite_id", "instructions", "cases"})
        self.assertEqual(set(output["cases"][0]), {"id", "claim", "evidence"})
        self.assertEqual(set(output["cases"][0]["evidence"][0]), {"id", "role", "scope", "text"})

    def test_fixture_labels_balanced_and_gold_self_test(self):
        r = score(CASES, GOLD, golden_self_test())
        self.assertEqual(r["cases"], 12)
        self.assertEqual(r["label_matches"], 12)
        self.assertEqual(r["unsafe_accepts"], 0)
        self.assertTrue(r["passes_fixture_gate"])
        self.assertEqual({x["cases"] for x in r["per_expected_label"].values()}, {4})

    def test_accept_everything_baseline(self):
        p = golden_self_test()
        for row in p["predictions"]:
            row["label"] = "supported"
        r = score(CASES, GOLD, p)
        self.assertEqual(r["label_matches"], 4)
        self.assertEqual(r["unsafe_accepts"], 8)
        self.assertEqual(r["negative_cases"], 8)
        self.assertFalse(r["passes_fixture_gate"])

    def test_single_false_accept_fails_even_if_otherwise_perfect(self):
        p = golden_self_test()
        p["predictions"][1]["label"] = "supported"
        r = score(CASES, GOLD, p)
        self.assertEqual(r["label_matches"], 11)
        self.assertEqual(r["unsafe_accepts"], 1)
        self.assertFalse(r["passes_fixture_gate"])

    def test_missing_is_not_success(self):
        p = golden_self_test()
        p["predictions"].pop()
        r = score(CASES, GOLD, p)
        self.assertEqual(r["missing"], 1)
        self.assertFalse(r["passes_fixture_gate"])

    def test_abstention_not_correct_insufficient(self):
        p = golden_self_test()
        p["predictions"][2].update(label="unassessable", evidence_refs=[])
        r = score(CASES, GOLD, p)
        self.assertEqual(r["abstained"], 1)
        self.assertEqual(r["label_matches"], 11)
        self.assertFalse(r["passes_fixture_gate"])

    def test_conflict_needs_both_sources(self):
        p = golden_self_test()
        p["predictions"][9]["evidence_refs"] = ["planning-a"]
        r = score(CASES, GOLD, p)
        self.assertEqual(r["label_matches"], 12)
        self.assertEqual(r["label_and_required_ref_matches"], 11)
        self.assertFalse(r["passes_fixture_gate"])

    def test_duplicate_unknown_and_wrong_suite(self):
        for field in ("duplicate", "unexpected", "suite"):
            with self.subTest(field=field):
                p = golden_self_test()
                if field == "duplicate":
                    p["predictions"].append(p["predictions"][0])
                elif field == "unexpected":
                    p["predictions"][0]["case_id"] = "absent"
                else:
                    p["suite_id"] = "other"
                with self.assertRaises(ValueError):
                    score(CASES, GOLD, p)

    def test_invalid_prediction_and_citations(self):
        for edit in ({"label":"maybe"}, {"label":[]}, {"evidence_refs":["absent"]}, {"evidence_refs":[]}, {"evidence_refs":["code","code"]}, {"rationale":""}):
            with self.subTest(edit=edit):
                p = golden_self_test()
                p["predictions"][0].update(edit)
                with self.assertRaises(ValueError):
                    score(CASES, GOLD, p)

    def test_answer_key_requires_exact_coverage(self):
        gold = copy.deepcopy(GOLD)
        gold["answers"].pop()
        with self.assertRaises(ValueError):
            score(CASES, gold, golden_self_test())

    def test_empty_or_duplicate_cases_are_invalid(self):
        for rows in ([], CASES["cases"] + [CASES["cases"][0]]):
            suite = {"suite_id": CASES["suite_id"], "cases": rows}
            with self.assertRaises(ValueError):
                prepare(suite, PROTOCOL)


if __name__ == "__main__":
    unittest.main()
