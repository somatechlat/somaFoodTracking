# SPDX-License-Identifier: Apache-2.0
"""SOMA AI — intelligence woven through the whole platform (ADR-SFT-006).

The platform connects to the existing SOMA AI agent & models (somatech.dev)
through one gateway adapter. AI is an *enhancement everywhere*, never a
dependency: every call degrades gracefully when the gateway is unreachable or
unconfigured.
"""
