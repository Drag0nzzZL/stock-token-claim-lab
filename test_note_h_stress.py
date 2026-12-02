import unittest
from decimal import Decimal as D
from note_h_stress import DEFAULT_CLAIM, PathOutcome, run_experiment, unsecured_fraction


class StressTests(unittest.TestCase):
    def setUp(self):
        self.base, self.grid, self.timeline = run_experiment()

    def test_presentation_benchmarks(self):
        self.assertEqual([row["eventual_cash_usd"] for row in self.base],
                         [100000, 100000, 40000])
        self.assertEqual([row["final_principal_loss_usd"] for row in self.base],
                         [0, 0, 60000])

    def test_freeze_boundary(self):
        frozen = PathOutcome("freeze", DEFAULT_CLAIM, DEFAULT_CLAIM, 30)
        for day in (0, 1, 29):
            self.assertEqual(frozen.received_by(day), 0)
        for day in (30, 31, 365):
            self.assertEqual(frozen.received_by(day), 100000)

    def test_undated_estate_payment(self):
        issuer = self.base[2]
        self.assertEqual(issuer["received_day0_usd"], 0)
        self.assertIsNone(issuer["received_day30_usd"])
        self.assertIsNone(issuer["pv_shortfall_usd"])
        missing = [row for row in self.timeline if row["cumulative_cash_usd"] is None]
        self.assertEqual([row["horizon_day"] for row in missing], [30, 180, 365])

    def test_waterfall_boundaries(self):
        for assets, expected in [("0", "0"), ("2", "0"), ("4", "0.5"),
                                 ("6", "1"), ("99", "1")]:
            self.assertEqual(unsecured_fraction(D(assets), D(2), D(4)), D(expected))

    def test_recovery_grid(self):
        self.assertEqual(len(self.grid), 9)
        self.assertEqual({row["recovery_fraction"] for row in self.grid},
                         {D("0.2"), D("0.4"), D("0.8")})
        for row in self.grid:
            self.assertEqual(row["eventual_cash_usd"] + row["final_principal_loss_usd"],
                             row["claim_due_usd"])

    def test_discounting(self):
        result = [r for r in self.grid if r["settlement_day"] == 365 and
                  r["recovery_fraction"] == D("0.4")][0]
        self.assertEqual(result["pv_shortfall_usd"], D("61904.76"))
        for fraction in (D("0.2"), D("0.4"), D("0.8")):
            gaps = [r["pv_shortfall_usd"] for r in self.grid if r["recovery_fraction"] == fraction]
            self.assertLess(gaps[0], gaps[1])
            self.assertLess(gaps[1], gaps[2])
        for row in run_experiment(rate=D(0))[1]:
            self.assertEqual(row["pv_shortfall_usd"], row["final_principal_loss_usd"])

    def test_short_horizon_gap(self):
        for row in self.grid:
            expected = row["final_principal_loss_usd"] if row["settlement_day"] == 30 else 100000
            self.assertEqual(row["day30_cash_gap_usd"], expected)

    def test_invalid_parameters(self):
        for claim in ("0", "-1", "1000001", "NaN", "2.001"):
            with self.subTest(claim=claim), self.assertRaises(ValueError):
                run_experiment(claim=D(claim))
        for rate in ("-0.01", "Infinity"):
            with self.subTest(rate=rate), self.assertRaises(ValueError):
                run_experiment(rate=D(rate))
        with self.assertRaises(ValueError):
            unsecured_fraction(D(2), D(1), D(0))


if __name__ == "__main__":
    unittest.main()
