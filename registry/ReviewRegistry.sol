// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

/// Records commitments to off-chain institutional review documents.
contract ReviewRegistry {
    address public immutable reviewer;
    mapping(bytes32 => uint256) public latestVersion;
    mapping(bytes32 => mapping(uint256 => bytes32)) public digestAt;
    event Recorded(bytes32 indexed productKey, uint256 indexed version, bytes32 digest);

    constructor() {
        reviewer = msg.sender;
    }

    function record(bytes32 productKey, uint256 expectedVersion, bytes32 digest) external {
        require(msg.sender == reviewer, "reviewer only");
        require(productKey != bytes32(0) && digest != bytes32(0), "empty key or digest");
        uint256 next = latestVersion[productKey] + 1;
        require(expectedVersion == next, "stale or skipped version");
        latestVersion[productKey] = next;
        digestAt[productKey][next] = digest;
        emit Recorded(productKey, next, digest);
    }
}
