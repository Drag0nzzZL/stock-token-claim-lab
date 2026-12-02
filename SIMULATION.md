# Reproducing the Note H stress experiment

The experiment follows cash on a USD 100,000 claim due today to an institutional holder. Under the hypothetical Note H terms, the investor is an unsecured creditor of the note issuer. The issuer owns the hedge shares held by an independent custodian. All cash amounts are USD.

## Run and test

Use Python 3.10 or later. Run the commands below from the directory containing this file. The simulator and eight unit tests use only the Python standard library. Python executes the files directly.

```sh
python note_h_stress.py
python -m unittest -v test_note_h_stress
```

The first command writes three base paths, nine issuer sensitivity cells and twelve horizon observations to `results/`. To run a different claim amount or discount rate, choose another output folder so the baseline results remain available.

```sh
python note_h_stress.py --claim 25000 --rate 0.03 --out trial_results
```

The claim is part of the assumed USD 1 million unsecured creditor class. Changing the holder's claim leaves the total class amount fixed and changes the balance attributed to the other creditors.

The supplied figure can be regenerated after running the default experiment. This optional step requires Matplotlib 3.5 or later.

```sh
python -m pip install matplotlib
python plot_sensitivity.py
```

## Experiment design

The reference stock price stays fixed. The experiment changes one intermediary failure at a time and treats the holder's payment as a single settlement. The no-failure counterfactual pays the claim immediately. In the custodian-failure branch the issuer remains solvent, has no spare liquidity and uses its contractual suspension right. The custodian releases the entire hedge on day 30, and the issuer then pays the note in full. In the issuer-failure branch the custodian continues operating. The holder shares in the unsecured estate and has no direct lien on the shares. The reference issuer-failure branch assumes a later payout and leaves the estate distribution date open.

The sensitivity sweep supplies an explicit issuer estate and settlement date. Let A be estate assets available for distribution after realization costs, including any realized hedge proceeds once. Let S be prior-ranking claims and U be the total admitted pari passu unsecured claims, including Note H. The unsecured payout fraction is `r = min(1, max(0, A − S) / U)`. With S = 400,000 and U = 1,000,000, the three hypothetical asset levels A = 600,000, 800,000 and 1,200,000 produce 20%, 40% and 80% recovery. There are no additional liens, guarantees, setoff rights or collateral payouts in the model. Choosing A = 800,000 reproduces the presentation's 40% recovery assumption. These asset pools illustrate the priority rule. They do not estimate an actual estate.

For a claim Q, final payout P and settlement day T, cash received through day h is zero until T, then P. The immediate or day-h cash gap is Q minus cumulative receipts. The final principal loss is Q − P. With an illustrative 5% effective annual rate, discounted shortfall is `Q − P / (1.05 ** (T/365))`. This metric includes principal loss and the cost of waiting for the cash that is eventually paid. In the dated issuer sweeps, T takes 30, 180 and 365 days. Day 30 means the end of that day, including the payment.

## Outputs and checks

| File | What it contains |
|---|---|
| `results/base_paths.csv` | Day-zero receipts, day-30 receipts and gap, nominal final loss and discounted shortfall for three paths. Empty cells indicate unknown timing. |
| `results/issuer_sensitivity.csv` | The estate assets, rank inputs, payout fraction, settlement day and cash results for all nine issuer cells. |
| `results/cash_timeline.csv` | Cumulative cash and funding gap on days 0, 30, 180 and 365. Receipts after day 0 are unknown in the undated issuer branch. |
| `results/issuer_sensitivity.png` | Discounted shortfall for the nine dated issuer cases, labeled to the nearest dollar. |

Expected benchmarks: immediate payment has zero shortfall. The 30-day custodian freeze has zero principal loss and USD 400.21 discounted shortfall. The baseline issuer failure returns USD 40,000 eventually, leaving USD 60,000 of the claim unpaid. Its discounted shortfall is unknown until a settlement date is assumed. At 40% recovery and a 365-day wait, discounted shortfall is USD 61,904.76. CSV calculations round to cents.

The tests cover the three benchmark payouts, inclusive day-30 settlement, explicit unknown dates, the unsecured waterfall floor and cap, cash conservation in all nine cells, discounting, horizon-dependent gaps and invalid inputs. These are conditional scenario outcomes. The experiment assigns no event frequency, joint-default correlation or probability to a stress cell. The ordinal screening scores are not inputs to the cash calculations.
