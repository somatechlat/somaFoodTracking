# SPDX-License-Identifier: Apache-2.0
"""Console URLs for the SOMA AI agent settings screen (DEC-L28)."""
from django.urls import path

from apps.ai.views import agent_settings

urlpatterns = [
    path("ai/settings", agent_settings, name="ai-agent-settings"),
]
