# SPDX-License-Identifier: Apache-2.0
# PRODUCTION Vault topology (docs/30 §3.1.4) — 3-node HA Raft + KMS auto-unseal.
#
# NOT used on the dev machine: dev runs `vault server -dev` from docker-compose
# (single node, in-memory, unsealed). This file is the production reference so
# the promotion is configuration-only. Rules of record (docs/30 §3.1.4):
#   * Raft-replicated secrets store, 3 nodes across failure domains;
#   * KMS auto-unseal; seal-on-failure — never fall open;
#   * every secret operation audited, audit device persisted off-box;
#   * dynamic DB credentials with rotation + short TTLs; workload auth via
#     AppRole/JWT (the app never holds a root token in production);
#   * `somafoodtracking/secrets.json` must NEVER exist in production.

ui = true

storage "raft" {
  path    = "/opt/vault/data"
  node_id = "vault-1"

  retry_join {
    leader_api_addr = "https://vault-1.internal:8200"
  }
  retry_join {
    leader_api_addr = "https://vault-2.internal:8200"
  }
  retry_join {
    leader_api_addr = "https://vault-3.internal:8200"
  }
}

# Auto-unseal via KMS. On KMS loss the vault stays sealed (fail closed).
seal "awskms" {
  region     = "eu-west-1"
  kms_key_id = "alias/vault-unseal"
}

listener "tcp" {
  address       = "0.0.0.0:8200"
  tls_cert_file = "/etc/vault/tls/vault.crt"
  tls_key_file  = "/etc/vault/tls/vault.key"
}

api_addr     = "https://vault-1.internal:8200"
cluster_addr = "https://vault-1.internal:8201"

# Audit device (immutable, shipped off-box) — enable at bootstrap:
#   vault audit enable file file_path=/var/log/vault/audit.log
