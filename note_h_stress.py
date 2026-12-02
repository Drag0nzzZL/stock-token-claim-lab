"""Run the Note H deterministic legal-claim and liquidity stress experiment."""

import argparse
import csv
from dataclasses import dataclass
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path


D = Decimal
CENT = D("0.01")
DEFAULT_CLAIM = D("100000")
DEFAULT_RATE = D("0.05")
SCENARIO_DAYS = (30, 180, 365)
SCENARIO_ASSETS = (D("600000"), D("800000"), D("1200000"))
PRIOR_CLAIMS = D("400000")
PARI_PASSU_CLAIMS = D("1000000")
HORIZONS = (0, 30, 180, 365)


def nonnegative(name, value):
    if not value.is_finite() or value < 0:
        raise ValueError(f"{name} must be a finite, nonnegative number")


def dollars(value):
    return value.quantize(CENT, rounding=ROUND_HALF_UP)


def unsecured_fraction(estate_assets, prior_claims, unsecured_claims):
    """Net distributable assets are after costs, before prior/ranking claims."""
    for name, value in (("estate assets", estate_assets), ("prior claims", prior_claims),
                        ("unsecured claims", unsecured_claims)):
        nonnegative(name, value)
    if unsecured_claims == 0:
        raise ValueError("pari passu claims must be positive")
    residual = max(D(0), estate_assets - prior_claims)
    return min(D(1), residual / unsecured_claims)


@dataclass(frozen=True)
class PathOutcome:
    name: str
    due: Decimal
    cash_at_settlement: Decimal
    settlement_day: int | None

    def __post_init__(self):
        nonnegative("claim", self.due)
        nonnegative("payout", self.cash_at_settlement)
        if self.cash_at_settlement > self.due:
            raise ValueError("payout exceeds the admitted claim")
        if self.settlement_day is not None and self.settlement_day < 0:
            raise ValueError("settlement day must be nonnegative")

    def received_by(self, horizon):
        """Inclusive end-of-day observation, with None for an unknown future date."""
        if horizon < 0:
            raise ValueError("negative observation horizon")
        if self.settlement_day is None:
            return D(0) if horizon == 0 else None
        return self.cash_at_settlement if horizon >= self.settlement_day else D(0)

    @property
    def final_loss(self):
        return self.due - self.cash_at_settlement

    def discounted_shortfall(self, annual_rate):
        nonnegative("discount rate", annual_rate)
        if self.settlement_day is None:
            return None
        discount = (1 + annual_rate) ** (D(self.settlement_day) / 365)
        return self.due - self.cash_at_settlement / discount


def summary_row(path, rate):
    received = path.received_by(30)
    pv_gap = path.discounted_shortfall(rate)
    return {
        "path": path.name,
        "claim_due_usd": dollars(path.due),
        "settlement_day": path.settlement_day,
        "received_day0_usd": dollars(path.received_by(0)),
        "received_day30_usd": dollars(received) if received is not None else None,
        "day30_cash_gap_usd": dollars(path.due - received) if received is not None else None,
        "eventual_cash_usd": dollars(path.cash_at_settlement),
        "final_principal_loss_usd": dollars(path.final_loss),
        "annual_discount_rate": rate,
        "pv_shortfall_usd": dollars(pv_gap) if pv_gap is not None else None,
    }


def run_experiment(claim=DEFAULT_CLAIM, rate=DEFAULT_RATE):
    nonnegative("claim", claim)
    nonnegative("discount rate", rate)
    if not 0 < claim <= PARI_PASSU_CLAIMS:
        raise ValueError("claim must be positive and part of the $1m unsecured class")
    if claim != dollars(claim):
        raise ValueError("claim must be stated in USD to whole cents")
    base_recovery = unsecured_fraction(D("800000"), PRIOR_CLAIMS, PARI_PASSU_CLAIMS)
    paths = [
        PathOutcome("No failure", claim, claim, 0),
        PathOutcome("Custodian failure", claim, claim, 30),
        PathOutcome("Note issuer failure", claim, dollars(claim * base_recovery), None),
    ]
    summary = [summary_row(path, rate) for path in paths]
    sensitivity = []
    for assets in SCENARIO_ASSETS:
        fraction = unsecured_fraction(assets, PRIOR_CLAIMS, PARI_PASSU_CLAIMS)
        for day in SCENARIO_DAYS:
            path = PathOutcome("Note issuer failure", claim, dollars(claim * fraction), day)
            sensitivity.append({
                "estate_assets_usd": assets, "prior_claims_usd": PRIOR_CLAIMS,
                "unsecured_class_usd": PARI_PASSU_CLAIMS, "recovery_fraction": fraction,
                **summary_row(path, rate),
            })
    timeline = []
    for path in paths:
        for day in HORIZONS:
            cash = path.received_by(day)
            timeline.append({
                "path": path.name, "horizon_day": day,
                "cumulative_cash_usd": dollars(cash) if cash is not None else None,
                "cash_gap_usd": dollars(claim - cash) if cash is not None else None,
            })
    return summary, sensitivity, timeline


def write_csv(filename, rows):
    with filename.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--claim", type=D, default=DEFAULT_CLAIM, help="USD due at day 0")
    parser.add_argument("--rate", type=D, default=DEFAULT_RATE, help="effective annual rate")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent / "results")
    args = parser.parse_args()
    try:
        summary, sensitivity, timeline = run_experiment(args.claim, args.rate)
    except ValueError as error:
        parser.error(str(error))
    args.out.mkdir(parents=True, exist_ok=True)
    for filename, rows in [("base_paths.csv", summary), ("issuer_sensitivity.csv", sensitivity),
                           ("cash_timeline.csv", timeline)]:
        write_csv(args.out / filename, rows)
    for row in summary:
        print(f"{row['path']}: final cash {row['eventual_cash_usd']} USD; "
              f"principal loss {row['final_principal_loss_usd']} USD")
    print(f"Wrote {len(summary)} base paths and {len(sensitivity)} sensitivity cells to {args.out}")


if __name__ == "__main__":
    main()
