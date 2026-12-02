"""Run with python -B -m unittest discover -s path/to/assessment -v."""
import json
import unittest

from assess import ANCHORS, CLAIMS, HERE, assess, classify, grade


def note_h():
    return json.loads((HERE / "note_h_input.json").read_text(encoding="utf-8"))


class AssessmentTests(unittest.TestCase):
    def test_matches_complete_presentation_record(self):
        schema = json.loads((HERE / "claim_schema.json").read_text(encoding="utf-8"))
        self.assertEqual(assess(note_h()), schema["examples"][0])

    def test_four_unambiguous_classes(self):
        for key, expected in CLAIMS.items():
            with self.subTest(key=key):
                self.assertEqual(classify({k: k == key for k in CLAIMS}), expected)

    def test_disputed_or_multileg_underlying_claim(self):
        c = note_h()
        c["holder_facts"]["holder_is_party_to_single_stock_swap"] = True
        result = assess(c)
        self.assertEqual((result["primary_claim"], result["review"]), ("unresolved", "escalate"))

    def test_absent_or_unknown_holder_facts(self):
        candidates = dict.fromkeys(CLAIMS, False)
        self.assertEqual(classify(candidates), "unresolved")
        candidates["holder_owns_separate_stock_linked_security"] = True
        candidates["holder_is_party_to_single_stock_swap"] = None
        self.assertEqual(classify(candidates), "unresolved")
        del candidates["holder_is_party_to_single_stock_swap"]
        self.assertEqual(classify(candidates), "unresolved")

    def test_hedge_and_settlement_cannot_assign_primary_claim(self):
        c = note_h()
        c["metadata"]["settlement"] = "elective"
        c["metadata"]["custody"] = "Different hedge custody arrangement"
        self.assertEqual(assess(c)["primary_claim"], "linked_security")

    def test_rubric_grades(self):
        for dim, conditions in ANCHORS.items():
            paths = {"/risk_scores/" + dim}
            for score, tag in enumerate(conditions, 1):
                with self.subTest(dim=dim, tag=tag):
                    self.assertEqual(grade(dim, {"status":"confirmed","anchors":[tag]}, paths), score)

    def test_strongest_compatible_redemption_clause_controls(self):
        c = note_h()
        c["rubric_terms"]["redemption"]["anchors"].append("on_demand")
        self.assertEqual(assess(c)["risk_scores"]["redemption"], 3)

    def test_unknown_or_conflicting_risk_evidence(self):
        for status in ("missing", "conflicting"):
            c = note_h()
            c["rubric_terms"]["redemption"]["status"] = status
            self.assertIsNone(assess(c)["risk_scores"]["redemption"])

    def test_absence_of_a_clause_blocks_unsupported_inference(self):
        c = note_h()
        c["evidence"] = [e for e in c["evidence"] if e["ref"] != "H.1"]
        result = assess(c)
        self.assertEqual(result["primary_claim"], "unresolved")
        self.assertIsNone(result["risk_scores"]["intermediary_failure"])

    def test_review_gate_in_isolation(self):
        # Controlled policy test. Isolate each Boolean trigger independently.
        c = note_h()
        for axis, tags in ANCHORS.items():
            c["rubric_terms"][axis] = {"status":"confirmed","anchors":[tags[1]]}
        self.assertEqual(assess(c)["review"], "standard_review")
        for axis, tags in ANCHORS.items():
            with self.subTest(axis=axis):
                c["rubric_terms"][axis]["anchors"] = [tags[2]]
                self.assertEqual(assess(c)["review"], "escalate")
                c["rubric_terms"][axis] = {"status":"missing","anchors":[]}
                self.assertEqual(assess(c)["review"], "escalate")
                c["rubric_terms"][axis] = {"status":"confirmed","anchors":[tags[1]]}
        c["holder_facts"] = {}
        self.assertEqual(assess(c)["review"], "escalate")

    def test_invalid_anchor_rejected(self):
        c = note_h()
        c["rubric_terms"]["redemption"]["anchors"] = ["undocumented_term"]
        with self.assertRaises(ValueError):
            assess(c)

    def test_indicator_type_checked(self):
        with self.assertRaises(ValueError):
            classify(dict.fromkeys(CLAIMS, "false"))


if __name__ == "__main__":
    unittest.main()
