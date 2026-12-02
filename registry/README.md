# Local review registry

The contract records a versioned commitment to a file. Keep the signed or analyst-approved file off-chain and hash its exact bytes with `python commitment.py review.json`. A fresh deployment starts every product at version zero. The next version is one. Only the deployer can record an update. The hash attests to byte identity, not the accuracy of the assessment.

With native Solidity 0.8.30, run `solc --bin --abi ReviewRegistry.sol -o build` in this folder. With Foundry and the matching compiler installed, run `forge test -vv` here to exercise sequential updates, separate product keys, role checks, event contents and invalid or stale inputs in a local EVM. The distribution was compiled with solc. Python checks were executed separately. Foundry runtime execution is not part of the recorded test results.

For a local demonstration, deploy in Remix VM as described in the root README. Call `record(key,1,digest)` and compare `digestAt(key,1)` to the independently recomputed digest. A second version retains the first commitment. For a multi-reviewer production service, key rotation, revocation policy and legal access controls would need additional design.
