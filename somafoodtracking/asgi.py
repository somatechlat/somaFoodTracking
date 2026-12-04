# SPDX-License-Identifier: Apache-2.0
"""ASGI entry point (NFR-SFT-07)."""
import os

from django.core.asgi import get_asgi_application

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "somafoodtracking.settings")

application = get_asgi_application()
