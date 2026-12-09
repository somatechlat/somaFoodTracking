# SPDX-License-Identifier: Apache-2.0
"""Settings for SomaFoodTracking (SomaCore).

Secrets model (SEC-SFT-06, SFT-09 §3): `somafoodtracking/secrets.json` is the
ONLY source of secret material (SECRET_KEY, PostgreSQL credentials, REDIS_URL,
AI_API_KEY, BRIDGE_WEBHOOK_URL). No environment-variable fallbacks, no insecure
default secret key, no SQLite — a missing file or key fails closed with
ImproperlyConfigured (generate it with `scripts/init_secrets.py`).

Non-secret runtime knobs (topology, tolerances, feature flags) stay on env vars.
See SFT-03 §3/§6 and SFT-09.
"""
import os
from pathlib import Path

from somafoodtracking.secrets_loader import load_secrets

BASE_DIR = Path(__file__).resolve().parent.parent

ENV = os.environ.get("SOMA_ENV", "dev")  # dev | staging | prod
DEBUG = ENV == "dev"

# --- Secrets: one file, strict (no env fallbacks, no defaults) -------------
SECRETS_PATH = Path(__file__).resolve().parent / "secrets.json"
SECRETS = load_secrets(SECRETS_PATH)

SECRET_KEY = SECRETS["SECRET_KEY"]

ALLOWED_HOSTS = [
    h for h in os.environ.get("SOMA_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h
]

# --- Database: PostgreSQL only (NFR-SFT-01). Credentials come exclusively
# from secrets.json — never from the environment. Only TOPOLOGY (host/port,
# not credentials) may be overridden via env for cluster vs host tooling. ---
_db = dict(SECRETS["DATABASE"])
_db["HOST"] = os.environ.get("SOMA_DB_HOST", _db["HOST"])
_db["PORT"] = os.environ.get("SOMA_DB_PORT", _db["PORT"])
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": _db["NAME"],
        "USER": _db["USER"],
        "PASSWORD": _db["PASSWORD"],
        "HOST": _db["HOST"],
        "PORT": _db["PORT"],
        "CONN_MAX_AGE": 60,
    }
}

# --- Redis / Celery (outbox dispatcher, SFT-03 §3.2). The URL may carry a
# password, so it lives in secrets.json, not the environment. ---
REDIS_URL = SECRETS["REDIS_URL"]
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_TASK_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]
# Outbox pump (SFT-03 §3.2): beat drives dispatch_outbox every minute so the
# transactional outbox is drained continuously (sft-beat + sft-worker).
CELERY_BEAT_SCHEDULE = {
    "dispatch-outbox": {
        "task": "apps.interop.tasks.dispatch_outbox",
        "schedule": 60.0,
    },
    # Kafka outbox pump (docs/30 §3.1.6): drain OutboxEvent rows to Kafka every minute.
    "dispatch-events-outbox": {
        "task": "apps.events.tasks.dispatch_outbox",
        "schedule": 60.0,
    },
}

# --- Cache (login rate limiting, SFT-09 §5). Shared in staging/prod. ---
if ENV == "dev":
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.locmem.LocMemCache",
            "LOCATION": "somafoodtracking",
        }
    }
else:
    CACHES = {
        "default": {
            "BACKEND": "django.core.cache.backends.redis.RedisCache",
            "LOCATION": REDIS_URL,
        }
    }

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # third party
    "rest_framework",
    "drf_spectacular",
    # SomaCore bounded contexts (SFT-03 §4) + shared kernel
    "apps.core",
    "apps.identity",
    "apps.directory",
    "apps.catalog",
    "apps.traceability",
    "apps.interop",
    "apps.recall",
    "apps.compliance",
    "apps.sustainability",
    "apps.trust",
    "apps.portal",
    "apps.ai",
    "apps.farm",
    "apps.sensors",
    "apps.gs1",
    "apps.pos",
    "apps.agri",
    # Event transport (docs/30 §3): transactional outbox -> Kafka + MinIO/Vault seams.
    "apps.events",
]

MIDDLEWARE = [
    # SFT-09 §5: hardening headers on every response (must be first so its
    # response phase runs last and its headers win).
    "apps.core.security_middleware.SecurityHeadersMiddleware",
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # SomaInspect (PIPE feature): capture/redact API traffic (FR-SFT-49)
    "apps.interop.middleware.InspectMiddleware",
    # Audit trail of every mutating request (FR-SFT-42, G-SEC-02) — metadata only.
    "apps.core.audit.AuditMiddleware",
]

ROOT_URLCONF = "somafoodtracking.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "somafoodtracking.wsgi.application"
ASGI_APPLICATION = "somafoodtracking.asgi.application"

AUTH_USER_MODEL = "identity.SomaUser"

LANGUAGE_CODE = "en-us"
TIME_ZONE = "UTC"  # store/compare in UTC (SFT-07 §2)
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# --- Session & CSRF cookie hardening (SFT-09 §3/§5) ------------------------
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SECURE = ENV != "dev"
CSRF_COOKIE_HTTPONLY = True
CSRF_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SECURE = ENV != "dev"
# Browser POSTs must pass Django's Origin check. The console is served from
# these origins (edge :8000, Flutter :8080); without them a real browser POST
# (login, forms) is rejected as cross-origin. Topology/policy, not a secret —
# env-overridable like ALLOWED_HOSTS / DEV_CORS_ORIGINS.
CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.environ.get(
        "SOMA_CSRF_TRUSTED_ORIGINS",
        "http://localhost:8000,http://127.0.0.1:8000,"
        "https://localhost:8000,https://127.0.0.1:8000,"
        "http://localhost:8080,http://127.0.0.1:8080",
    ).split(",")
    if o.strip()
]
X_FRAME_OPTIONS = "DENY"
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"

# --- REST framework / SomaCommon API (SFT-07) ---
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.identity.authentication.BearerTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
        "apps.identity.permissions.ScopePermission",
    ],
    "DEFAULT_PAGINATION_CLASS": "apps.core.api.CursorPagination",
    "PAGE_SIZE": 50,
    "EXCEPTION_HANDLER": "apps.core.api.problem_exception_handler",
}

SPECTACULAR_SETTINGS = {
    "TITLE": "SomaCommon API",
    "DESCRIPTION": "One neutral traceability contract (SFT-07). Machine-first, schema-validated.",
    "VERSION": "1.0.0",
}

# --- Platform policy knobs (documented in SFT-06 §10 / SFT-04 §6) ---
SOMA = {
    # Quantity reconciliation tolerance for transformations (FR-SFT-05), percent.
    "QTY_TOLERANCE_PCT": float(os.environ.get("SOMA_QTY_TOLERANCE_PCT", "0.5")),
    # Allowed skew between event occurrence and recording before flagging late events (SFT-06 §10.4).
    "LATE_EVENT_SKEW_HOURS": int(os.environ.get("SOMA_LATE_EVENT_SKEW_HOURS", "72")),
    # Blockchain track (ADR-SFT-001 Track B): anchor event hashes to the FoodTraze Fabric network.
    "FABRIC_ENABLED": os.environ.get("SOMA_FABRIC_ENABLED", "false").lower() == "true",
    "FABRIC_NETWORK_DIR": os.environ.get(
        "SOMA_FABRIC_NETWORK_DIR", str(BASE_DIR / "foodtraze-network" / "food-traze-network")
    ),
    "FABRIC_CHANNEL": os.environ.get("SOMA_FABRIC_CHANNEL", "foodtraze-channel"),
    "FABRIC_CHAINCODE": os.environ.get("SOMA_FABRIC_CHAINCODE", "traze"),
    # SomaBridge outbound webhook (SFT-04 F8: recall -> credit-note proposal).
    # May embed a token — lives in secrets.json. Empty = queue only.
    "BRIDGE_WEBHOOK_URL": SECRETS["BRIDGE_WEBHOOK_URL"],
    # SOMA AI — the real Agent Zero agent (ADR-SFT-006, agente.soma.lat external API).
    "AI_API_BASE": os.environ.get("SOMA_AI_API_BASE", "https://agente.soma.lat/api"),
    "AI_API_KEY": SECRETS["AI_API_KEY"],
    "AI_MODEL": os.environ.get("SOMA_AI_MODEL", "agent-zero"),
    "AI_TIMEOUT_S": float(os.environ.get("SOMA_AI_TIMEOUT_S", "300")),
    # Optional Agent Zero project scoping (api_message `project_name`, first message
    # only). Must name a project activated in the agent — the SomaFoodTracking
    # project was created there (ADR-SFT-006).
    "AI_PROJECT_NAME": os.environ.get("SOMA_AI_PROJECT_NAME", "somafoodtracking"),
    # Voyant analysis engine (integration VOYANT-INT-SOMAFOOD-1.0): SomaFood
    # captures readings natively and syncs them to Voyant for analytics. URL +
    # service key live in secrets.json (fail-closed: empty = sync disabled).
    "VOYANT_BASE_URL": (SECRETS.get("VOYANT") or {}).get("BASE_URL", ""),
    "VOYANT_API_KEY": (SECRETS.get("VOYANT") or {}).get("API_KEY", ""),
    # Dev-only CORS allowlist for the Flutter web client (F-22: never echo
    # arbitrary Origins). Topology, not a credential — env-overridable.
    "DEV_CORS_ORIGINS": [
        o.strip()
        for o in os.environ.get(
            "SOMA_DEV_CORS_ORIGINS", "http://localhost:8080,http://127.0.0.1:8080"
        ).split(",")
        if o.strip()
    ],
}

# --- Event transport: Kafka + MinIO + Vault (docs/30 §3.1.1/§3.1.3/§3.1.4) ---
# Topology and knobs only — every value is env-driven so the same code runs on
# the dev machine and in production (docs/30 §3: config-only promotion). The
# S3/Vault clients FAIL CLOSED: empty credentials or an unreachable endpoint
# raise an explicit error — never a silent default. Transport credentials are
# injected by docker-compose (dev) / the secret broker (prod); `secrets.json`
# remains the source for application secrets (SEC-SFT-06).
SOMA_EVENTS = {
    # Kafka (partition key = tenant/RUC; RF/min-ISR data-driven, docs/30 §3.1.1).
    "KAFKA_BOOTSTRAP": os.environ.get("SOMA_KAFKA_BOOTSTRAP", "127.0.0.1:9092"),
    "KAFKA_EVENTS_TOPIC": os.environ.get("SOMA_KAFKA_EVENTS_TOPIC", "soma.events"),
    "KAFKA_DLQ_TOPIC": os.environ.get("SOMA_KAFKA_DLQ_TOPIC", "soma.events.dlq"),
    "KAFKA_TOPIC_PARTITIONS": int(os.environ.get("SOMA_KAFKA_TOPIC_PARTITIONS", "3")),
    "KAFKA_RF": int(os.environ.get("SOMA_KAFKA_RF", "1")),  # prod: 3 (docs/30 §3.1.1)
    "KAFKA_MIN_ISR": int(os.environ.get("SOMA_KAFKA_MIN_ISR", "1")),  # prod: 2
    "KAFKA_MESSAGE_TIMEOUT_MS": int(os.environ.get("SOMA_KAFKA_MESSAGE_TIMEOUT_MS", "10000")),
    # Outbox dispatcher (retry with exponential backoff, then dead-letter).
    "OUTBOX_MAX_ATTEMPTS": int(os.environ.get("SOMA_OUTBOX_MAX_ATTEMPTS", "5")),
    "OUTBOX_BACKOFF_BASE_S": float(os.environ.get("SOMA_OUTBOX_BACKOFF_BASE_S", "5")),
    "OUTBOX_BATCH_SIZE": int(os.environ.get("SOMA_OUTBOX_BATCH_SIZE", "100")),
    # MinIO evidence store (versioning + object-lock WORM, bucket sft-evidence).
    "S3_ENDPOINT": os.environ.get("SOMA_S3_ENDPOINT", "http://127.0.0.1:9000"),
    "S3_KEY": os.environ.get("SOMA_S3_KEY", ""),
    "S3_SECRET": os.environ.get("SOMA_S3_SECRET", ""),
    "S3_EVIDENCE_BUCKET": os.environ.get("SOMA_S3_EVIDENCE_BUCKET", "sft-evidence"),
    "S3_REGION": os.environ.get("SOMA_S3_REGION", "us-east-1"),
    # Vault KV v2 (dev-mode server in compose; prod = Raft + auto-unseal, docs/30).
    "VAULT_ADDR": os.environ.get("VAULT_ADDR", ""),
    "VAULT_TOKEN": os.environ.get("VAULT_TOKEN", ""),
    "VAULT_KV_MOUNT": os.environ.get("SOMA_VAULT_KV_MOUNT", "secret"),
    "VAULT_TIMEOUT_S": float(os.environ.get("SOMA_VAULT_TIMEOUT_S", "5")),
}
