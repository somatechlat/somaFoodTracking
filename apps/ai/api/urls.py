# SPDX-License-Identifier: Apache-2.0
from django.urls import path

from apps.ai.api.views import (
    AskEndView,
    AskView,
    AssistCaptureView,
    ChatResetView,
    LotStoryView,
    RecallRiskView,
)

urlpatterns = [
    path("ai/assist-capture", AssistCaptureView.as_view(), name="ai-assist-capture"),
    path("ai/lot-story", LotStoryView.as_view(), name="ai-lot-story"),
    path("ai/recall-risk", RecallRiskView.as_view(), name="ai-recall-risk"),
    path("ai/ask", AskView.as_view(), name="ai-ask"),
    path("ai/session/reset", ChatResetView.as_view(), name="ai-session-reset"),
    path("ai/ask/end", AskEndView.as_view(), name="ai-ask-end"),  # legacy alias (DEC-L28)
]
