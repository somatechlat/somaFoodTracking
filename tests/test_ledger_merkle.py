# SPDX-License-Identifier: Apache-2.0
"""Vector tests for the RFC 6962 SHA-256 Merkle tree (anchor format, SFT-03).

The vectors were produced with an independent oracle (openssl + xxd), not with
this package's code:

    L<n>  = SHA-256("soma-leaf-<n>")                              (leaf digest)
    H<n>  = SHA-256(0x00 || L<n>)                                 (leaf hash)
    R12   = SHA-256(0x01 || H1 || H2)
    root3 = SHA-256(0x01 || R12 || H3)
"""
from __future__ import annotations

import pytest

from apps.interop.merkle import merkle_proof, merkle_root, verify_merkle_proof

L1 = "2b992edc6d627aa9d266d73b761c6f9c3ca1cb4e33ce17c2e733150307b8ceea"
L2 = "845c7a358c2fbbefee747e35661572cae0f8a7283fce3667b076a1b935100741"
L3 = "5824c32c2930c7b55733257c65492241e3f8b26892d3b0ad916127b3f2e43e20"

H1 = "05ca61402f368a799d85211e7b0d38cfbfba0c71b7f333e7ac40d757a76737a0"
H2 = "b8c50f41632f3eb42ac02110529da801196cbba716a58b7aec8d2a1fa3275314"
H3 = "3594ed26b52d82c230ea70ea4fbcf60e3bb14e96f8cf944d4c8447e2d3cf4ba3"

ROOT1 = H1
ROOT2 = "7b39238b7b3ad82a8ecdcd02ad4e4a49b3f8244ce79f2362b7371e0fdfb18ce8"
ROOT3 = "1ea0448068112dafebfdd08fa535254144370ceb43a47d83c30da09dc58b5788"

LEAVES = [L1, L2, L3]


class TestMerkleRootVectors:
    def test_single_leaf_root(self):
        assert merkle_root([L1]) == ROOT1

    def test_two_leaf_root(self):
        assert merkle_root([L1, L2]) == ROOT2

    def test_three_leaf_root(self):
        assert merkle_root(LEAVES) == ROOT3

    def test_root_is_order_sensitive(self):
        assert merkle_root([L2, L1]) != ROOT2

    def test_bytes_leaves_equal_hex_leaves(self):
        assert merkle_root([bytes.fromhex(L1), bytes.fromhex(L2)]) == ROOT2

    def test_empty_leaf_list_is_undefined(self):
        with pytest.raises(ValueError, match="empty"):
            merkle_root([])

    @pytest.mark.parametrize("bad", ["", "zz", "abc", L1 + "00"])
    def test_invalid_leaf_hash_rejected(self, bad):
        with pytest.raises(ValueError):
            merkle_root([bad])


class TestMerkleProofVectors:
    def test_proof_for_leftmost_leaf_three_tree(self):
        # RFC 6962 PATH(0, D[0:3]) = [MTH(D[1:2]), MTH(D[2:3])] = [H2, H3]
        assert merkle_proof(LEAVES, 0) == [H2, H3]

    def test_proof_for_rightmost_leaf_three_tree(self):
        # RFC 6962 PATH(2, D[0:3]) = [MTH(D[0:2])] = [R12 = ROOT2]
        assert merkle_proof(LEAVES, 2) == [ROOT2]

    def test_proof_for_two_leaf_tree(self):
        assert merkle_proof([L1, L2], 0) == [H2]
        assert merkle_proof([L1, L2], 1) == [H1]

    def test_proof_for_single_leaf_is_empty(self):
        assert merkle_proof([L1], 0) == []

    def test_proof_index_out_of_range(self):
        with pytest.raises(IndexError):
            merkle_proof(LEAVES, 3)


class TestMerkleProofVerification:
    def test_leftmost_leaf_verifies(self):
        assert verify_merkle_proof(L1, 0, 3, [H2, H3], ROOT3) is True

    def test_rightmost_leaf_verifies(self):
        assert verify_merkle_proof(L3, 2, 3, [ROOT2], ROOT3) is True

    def test_single_leaf_verifies(self):
        assert verify_merkle_proof(L1, 0, 1, [], ROOT1) is True

    def test_wrong_root_fails(self):
        assert verify_merkle_proof(L1, 0, 3, [H2, H3], ROOT2) is False

    def test_tampered_leaf_fails(self):
        assert verify_merkle_proof(L2, 0, 3, [H2, H3], ROOT3) is False

    def test_tampered_proof_fails(self):
        assert verify_merkle_proof(L1, 0, 3, [H3, H3], ROOT3) is False

    def test_truncated_proof_fails(self):
        assert verify_merkle_proof(L1, 0, 3, [H2], ROOT3) is False

    def test_proof_round_trip_all_positions(self):
        for index in range(len(LEAVES)):
            proof = merkle_proof(LEAVES, index)
            assert verify_merkle_proof(LEAVES[index], index, 3, proof, ROOT3) is True
