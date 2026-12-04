# SPDX-License-Identifier: Apache-2.0
"""Settings for SomaFoodTracking (SomaCore).

12-factor, environment-driven. Production requires explicit env vars (secrets are
never literals — SEC-SFT-06). See SFT-03 §3/§6 and SFT-09.
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent

ENV = os.environ.get("SOMA_ENV", "dev")  # dev | staging | prod
DEBUG = ENV == "dev"

SECRET_KEY = os.environ.get("SOMA_SECRET_KEY", "dev-only-insecure-key" if ENV == "dev" else None)
if SECRET_KEY is None:
    raise RuntimeError("SOMA_SECRET_KEY is required outside dev (SEC-SFT-06)")

ALLOWED_HOSTS = [h for h in os.environ.get("SOMA_ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h]

# --- Database: PostgreSQL 16 in all non-dev environments (NFR-SFT-01). ---
# Dev/tests may use sqlite for a zero-dependency local run; docker-compose.dev.yml
# provides the real Postgres 16 + Redis stack.
if os.environ.get("SOMA_DATABASE_URL"):
    # postgres://user:pass@host:port/dbname
    import re

    m = re.match(r"postgres(?:ql)?://([^:]+):([^@]+)@([^:/]+):?(\d+)?/(\w+)", os.environ["SOMA_DATABASE_URL"])
    if not m:
        raise RuntimeError("SOMA_DATABASE_URL must be postgres://user:pass@host:port/db")
    user, password, host, port, db = m.groups()
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.postgresql",
            "NAME": db,
            "USER": user,
            "PASSWORD": password,
            "HOST": host,
            "PORT": port or "5432",
            "CONN_MAX_AGE": 60,
        }
    }
else:
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / "dev.sqlite3",
        }
    }

# --- Redis / Celery (outbox dispatcher, SFT-03 §3.2) ---
REDIS_URL = os.environ.get("SOMA_REDIS_URL", "redis://localhost:6379/0")
CELERY_BROKER_URL = REDIS_URL
CELERY_RESULT_BACKEND = REDIS_URL
CELERY_TASK_SERIALIZER = "json"
CELERY_ACCEPT_CONTENT = ["json"]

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
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    # SomaInspect (PIPE feature): capture/redact API traffic (FR-SFT-49)
    "apps.interop.middleware.InspectMiddleware",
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

# --- REST framework / SomaCommon API (SFT-07) ---
REST_FRAMEWORK = {
    "DEFAULT_SCHEMA_CLASS": "drf_spectacular.openapi.AutoSchema",
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "apps.identity.authentication.BearerTokenAuthentication",
        "rest_framework.authentication.SessionAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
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
    # SomaBridge outbound webhook (SFT-04 F8: recall -> credit-note proposal). Empty = queue only.
    "BRIDGE_WEBHOOK_URL": os.environ.get("SOMA_BRIDGE_WEBHOOK_URL", ""),
    # SOMA AI — the real Agent Zero agent (ADR-SFT-006, agente.soma.lat external API).
    "AI_API_BASE": os.environ.get("SOMA_AI_API_BASE", "https://agente.soma.lat/api"),
    "AI_API_KEY": os.environ.get("SOMA_AI_API_KEY", "REMOVED_EXPOSED_KEY" if ENV == "dev" else ""),
    "AI_MODEL": os.environ.get("SOMA_AI_MODEL", "agent-zero"),
    "AI_TIMEOUT_S": float(os.environ.get("SOMA_AI_TIMEOUT_S", "300")),
    # Optional Agent Zero project scoping (api_message `project_name`, first message
    # only). Must name a project activated in the agent — the SomaFoodTracking
    # project was created there (ADR-SFT-006).
    "AI_PROJECT_NAME": os.environ.get("SOMA_AI_PROJECT_NAME", "somafoodtracking"),
}
