# Different methods for putting stocks on chain

This research prototype helps an institutional reviewer determine which legal claim a stock token represents, identify contractual terms that need legal review, and quantify the cash consequences of a specific intermediary failure. It includes a fictional note, its coded legal evidence, reproducible stress results and a Solidity registry for recording off-chain file commitments.

## Run locally

Run these commands from the directory containing this README. Python 3.10 or later is sufficient for the assessment, experiment, digest utility and Python tests. These components use the standard library and run directly without a build step, accounts or a network connection.

```sh
python -B assessment/assess.py
python -B note_h_stress.py
python -B -m unittest discover -s assessment -v
python -B -m unittest -v test_note_h_stress
python -B -m unittest discover -s registry -v
```

The first command prints the structured Note H record. Look for `linked_security`, grades 3/2/3/2/2 and `escalate`. The second command writes CSV files to `results/`. The expected eventual receipts in the normal, custodian-only and issuer-only paths are USD 100,000, 100,000 and 40,000. The stress model takes its inputs from explicit case assumptions. A reviewer chooses and documents a scenario after inspecting the record.

## Project components

| Component | Entry point | Inputs and outputs |
|---|---|---|
| Holder-claim classification and scoring | `assessment/assess.py` | Reads analyst-coded terms and clause references. Emits a structured review record with five ordinal scores. |
| Cash-flow simulation | `note_h_stress.py` | Produces baseline cash paths and a two-dimensional sweep over estate assets and payout dates. |
| File commitment | `registry/commitment.py` | Computes SHA-256 over exact file bytes for comparison with a registered digest. |
| Versioned on-chain registry | `registry/ReviewRegistry.sol` | A designated reviewer commits each product version. Readers can retrieve the digest associated with that version. |

See [assessment details and test coverage](assessment/README.md) for the four claim classes, accepted inputs and handling of contradictory evidence. See [simulation assumptions and reproduction](SIMULATION.md) for the equations, boundary conditions, expected numerical results and optional figure-generation instructions.

## Compile and deploy the contract

Use Solidity compiler 0.8.30. For a CLI build with the native `solc` executable on the path, run:

```sh
solc --version
solc --bin --abi registry/ReviewRegistry.sol -o build
```

For a browser-local deployment, open `ReviewRegistry.sol` in Remix, set the compiler to 0.8.30 and compile the contract. In **Deploy & Run**, choose **Remix VM** with a compatible EVM version, select a simulated account, leave transaction value at zero and deploy `ReviewRegistry`. The contract sets the deployer as its reviewer during construction. This path uses simulated chain balances. See the [registry instructions](registry/README.md), [Solidity compiler guide](https://docs.soliditylang.org/en/v0.8.30/using-the-compiler.html) and [Remix deployment guide](https://remix-ide.readthedocs.io/en/latest/run.html).

To exercise the complete flow, save the assessment output to a file in your shell, then hash that same file. Keep those original bytes with the review.

```sh
python -B assessment/assess.py > note_h_record.json
python -B registry/commitment.py note_h_record.json
```

In the deployed contract, supply a nonzero 32-byte product key, version `1`, and the printed digest to `record`. For example, use the following opaque demonstration key.

```text
0x0000000000000000000000000000000000000000000000000000000000000001
```

Read `latestVersion(key)` and `digestAt(key, 1)`. A matching digest proves byte identity with the committed version. Verifying the contract, interpreting the underlying clauses and evaluating any legal opinion remain reviewer responsibilities. A revised record gets a new digest and version.
