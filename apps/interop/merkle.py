# SPDX-License-Identifier: Apache-2.0
"""RFC 6962 SHA-256 Merkle tree over event-log hashes (SFT-03 anchor format).

The Postgres hash-chained event log is the system of record; Fabric is the
notary. Before anchoring, a batch of event-log hashes is folded into one
Merkle root using the Certificate Transparency construction (RFC 6962 §2.1):

    MTH({d(0)})      = SHA-256(0x00 || d(0))
    MTH(D[0:n])      = SHA-256(0x01 || MTH(D[0:k]) || MTH(D[k:n]))

where k is the largest power of two smaller than n. Leaves are SHA-256
digests supplied as 64-char hex strings (or 32 raw bytes). No invented
cryptography: the leaf/node domain separation prefixes are exactly the ones
defined by RFC 6962, and SHA-256 is stdlib hashlib.
"""
from __future__ import annotations

import hashlib
import re
from collections.abc import Sequence

_HEX64 = re.compile(r"^[0-9a-fA-F]{64}$")


def _leaf_bytes(leaf: str | bytes) -> bytes:
    """Normalize a leaf to its 32 raw digest bytes."""
    if isinstance(leaf, bytes):
        if len(leaf) != 32:
            raise ValueError(f"leaf digest must be 32 bytes, got {len(leaf)}")
        return leaf
    if not isinstance(leaf, str) or not _HEX64.fullmatch(leaf):
        raise ValueError(f"leaf digest must be a 64-char hex sha256 string, got {leaf!r}")
    return bytes.fromhex(leaf)


def _leaf_hash(digest: bytes) -> bytes:
    return hashlib.sha256(b"\x00" + digest).digest()


def _node_hash(left: bytes, right: bytes) -> bytes:
    return hashlib.sha256(b"\x01" + left + right).digest()


def _split(n: int) -> int:
    """Largest power of two strictly smaller than n (n >= 2)."""
    k = 1
    while k * 2 < n:
        k *= 2
    return k


def _mth(nodes: Sequence[bytes]) -> bytes:
    """RFC 6962 Merkle Tree Hash of a list of raw leaf digests."""
    n = len(nodes)
    if n == 0:
        raise ValueError("merkle root is undefined for an empty leaf list")
    if n == 1:
        return _leaf_hash(nodes[0])
    k = _split(n)
    return _node_hash(_mth(nodes[:k]), _mth(nodes[k:]))


def merkle_root(leaf_hashes: Sequence[str | bytes]) -> str:
    """Return the RFC 6962 Merkle tree root (hex) of the batch's event hashes."""
    return _mth([_leaf_bytes(leaf) for leaf in leaf_hashes]).hex()


def merkle_proof(leaf_hashes: Sequence[str | bytes], index: int) -> list[str]:
    """RFC 6962 audit path (PATH) for the leaf at ``index`` (bottom-up, hex)."""
    nodes = [_leaf_bytes(leaf) for leaf in leaf_hashes]
    if not nodes:
        raise ValueError("merkle proof is undefined for an empty leaf list")
    if not 0 <= index < len(nodes):
        raise IndexError(f"leaf index {index} out of range for {len(nodes)} leaves")
    return [h.hex() for h in _path(nodes, index)]


def _path(nodes: Sequence[bytes], index: int) -> list[bytes]:
    n = len(nodes)
    if n == 1:
        return []
    k = _split(n)
    if index < k:
        return _path(nodes[:k], index) + [_mth(nodes[k:])]
    return _path(nodes[k:], index - k) + [_mth(nodes[:k])]


def verify_merkle_proof(
    leaf_hash: str | bytes,
    index: int,
    leaf_count: int,
    proof: Sequence[str],
    root: str,
) -> bool:
    """Verify an RFC 6962 audit path against a root.

    Returns True only when the recomputed Merkle tree hash equals ``root``.
    Malformed or truncated proofs return False — never an invented result.
    """
    if leaf_count < 1 or not 0 <= index < leaf_count:
        return False
    if not _HEX64.fullmatch(root):
        return False
    try:
        digest = _leaf_bytes(leaf_hash)
        siblings = [bytes.fromhex(p) for p in proof]
    except ValueError:
        return False
    for sibling in siblings:
        if len(sibling) != 32:
            return False
    remaining = list(reversed(siblings))  # consume the path from its tail
    try:
        computed = _recompute(index, leaf_count, digest, remaining)
    except IndexError:
        return False
    return not remaining and computed.hex() == root.lower()


def _recompute(index: int, n: int, digest: bytes, remaining: list[bytes]) -> bytes:
    if n == 1:
        return _leaf_hash(digest)
    k = _split(n)
    if index < k:
        left = _recompute(index, k, digest, remaining)
        return _node_hash(left, remaining.pop())
    left = remaining.pop()
    return _node_hash(left, _recompute(index - k, n - k, digest, remaining))
