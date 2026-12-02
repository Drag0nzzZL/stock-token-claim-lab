// SPDX-License-Identifier: MIT
pragma solidity 0.8.30;

import {ReviewRegistry} from "../ReviewRegistry.sol";

// Foundry implements this interface inside its local test EVM.
interface Vm {
    function prank(address sender) external;
    function expectRevert(bytes calldata reason) external;
    function expectEmit(bool topic1, bool topic2, bool topic3, bool data, address emitter) external;
}

contract ReviewRegistryTest {
    Vm internal constant vm = Vm(address(uint160(uint256(keccak256("hevm cheat code")))));
    bytes32 internal constant KEY = keccak256("NOTE-H");
    bytes32 internal constant D1 = sha256("illustrative version one");
    bytes32 internal constant D2 = sha256("illustrative version two");
    ReviewRegistry internal registry;
    event Recorded(bytes32 indexed productKey, uint256 indexed version, bytes32 digest);

    function setUp() public {
        registry = new ReviewRegistry();
    }

    function testDeployerBecomesReviewer() public view {
        require(registry.reviewer() == address(this));
        require(registry.latestVersion(KEY) == 0);
    }

    function testSequentialVersionsPreservePriorDigest() public {
        registry.record(KEY, 1, D1);
        registry.record(KEY, 2, D2);
        require(registry.latestVersion(KEY) == 2);
        require(registry.digestAt(KEY, 1) == D1);
        require(registry.digestAt(KEY, 2) == D2);
    }

    function testEachProductHasItsOwnSequence() public {
        bytes32 secondKey = keccak256("SECOND");
        registry.record(KEY, 1, D1);
        registry.record(KEY, 2, D2);
        registry.record(secondKey, 1, D2);
        require(registry.latestVersion(KEY) == 2);
        require(registry.latestVersion(secondKey) == 1);
        require(registry.digestAt(secondKey, 1) == D2);
    }

    function testRecordEmitsIndexedKeyVersionAndDigest() public {
        vm.expectEmit(true, true, false, true, address(registry));
        emit Recorded(KEY, 1, D1);
        registry.record(KEY, 1, D1);
    }

    function testOtherAddressCannotWrite() public {
        vm.expectRevert(abi.encodeWithSignature("Error(string)", "reviewer only"));
        vm.prank(address(0xBEEF));
        registry.record(KEY, 1, D1);
        require(registry.latestVersion(KEY) == 0);
    }

    function testEmptyKeyReverts() public {
        vm.expectRevert(abi.encodeWithSignature("Error(string)", "empty key or digest"));
        registry.record(bytes32(0), 1, D1);
        require(registry.latestVersion(bytes32(0)) == 0);
    }

    function testEmptyDigestReverts() public {
        vm.expectRevert(abi.encodeWithSignature("Error(string)", "empty key or digest"));
        registry.record(KEY, 1, bytes32(0));
        require(registry.latestVersion(KEY) == 0);
    }

    function testSkippedVersionReverts() public {
        vm.expectRevert(abi.encodeWithSignature("Error(string)", "stale or skipped version"));
        registry.record(KEY, 2, D2);
        require(registry.latestVersion(KEY) == 0);
        require(registry.digestAt(KEY, 2) == bytes32(0));
    }

    function testStaleVersionCannotReplaceHistory() public {
        registry.record(KEY, 1, D1);
        vm.expectRevert(abi.encodeWithSignature("Error(string)", "stale or skipped version"));
        registry.record(KEY, 1, D2);
        require(registry.latestVersion(KEY) == 1);
        require(registry.digestAt(KEY, 1) == D1);
    }
}
