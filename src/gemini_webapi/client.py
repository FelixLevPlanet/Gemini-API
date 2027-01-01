import asyncio
import builtins
import codecs
import contextlib
import io
import random
import secrets
import time
import uuid
from asyncio import Task
from collections.abc import AsyncGenerator, Iterator, Sequence
from datetime import UTC, datetime
from pathlib import Path
from textwrap import shorten
from typing import Any, Optional

import orjson as json
from curl_cffi.requests import AsyncSession, BrowserTypeLiteral, Cookies, Response
from curl_cffi.requests.exceptions import ReadTimeout

from .components import ChatMixin, GemMixin, ResearchMixin
from .constants import (
    ARTIFACTS_RE,
    BROWSER_TYPE,
    CARD_CONTENT_RE,
    COOKIE_1PSID,
    COOKIE_1PSIDTS,
    DEFAULT_LANGUAGE,
    DEFAULT_METADATA,
    DEFAULT_PUSH_ID,
    GEM_FLAG_INDEX,
    GEMINI_ADVANCED_QUOTA_PAYLOAD,
    GEMINI_FLASH_QUOTA_PAYLOAD,
    GRPC,
    MODEL_HEADER_KEY,
    MODEL_PREFIX_RE,
    STREAMING_FLAG_INDEX,
    TEMPORARY_CHAT_FLAG_INDEX,
    AccountStatus,
    Endpoint,
    ErrorCode,
    Field,
    Headers,
    Model,
    format_http_version,
    warn_deprecated_model,
)
from .exceptions import (
    APIError,
    AuthError,
    GeminiError,
    ModelInvalidError,
    TemporarilyBlockedError,
    TimeoutError,
    UsageLimitExceededError,
)
from .types import (
    AvailableModel,
    Candidate,
    ChatHistory,
    ChatInfo,
    Citation,
    DeepResearchDocument,
    DeepResearchPlan,
    Gem,
    GeneratedImage,
    GeneratedMedia,
    GeneratedVideo,
    ModelOutput,
    RPCData,
    WebImage,
)
from .utils import (
    StreamingFrameParser,
    clear_cookies_cache,
    extract_citations,
    extract_cookie_value,
    extract_deep_research_document,
    extract_deep_research_plan,
    extract_json_from_response,
    get_access_token,
    get_delta_by_fp_len,
    get_nested_value,
    get_rich_content_field,
    logger,
    parse_file_name,
    rotate_1psidts,
    running,
    save_cookies,
    upload_file,
)


class GeminiClient(ChatMixin, GemMixin, ResearchMixin):
    """Async requests client interface for gemini.google.com.

    `secure_1psid` must be provided unless the optional dependency `browser-cookie3` is installed, and
    you have logged in to google.com in your local browser.

    Parameters
    ----------
    secure_1psid: `str`, optional
        __Secure-1PSID cookie value.
    secure_1psidts: `str`, optional
        __Secure-1PSIDTS cookie value, some Google accounts don't require this value, provide only if it's in the cookie list.
    proxy: `str`, optional
        Proxy URL.
    kwargs: `dict`, optional
        Additional arguments which will be passed to the http client.
        Refer to `curl_cffi.requests.AsyncSession` for more information.

    Raises
    ------
    `ValueError`
        If `browser-cookie3` is installed but cookies for google.com are not found in your local browser storage.

    """

    __slots__ = [
        "_abuse_status",
        "_base_psid",
        "_cookie_source",
        "_cookies",
        "_gems",  # From GemMixin
        "_lock",
        "_model_registry",
        "_quotas",
        "_recent_chats",  # From ChatMixin
        "_reqid",
        "_running",
        "_sessionid",
        "_usage_info",
        "access_token",
        "account_status",
        "activity_task",
        "auto_close",
        "auto_refresh",
        "build_label",
        "client",
        "close_delay",
        "close_task",
        "impersonate",
        "kwargs",
        "language",
        "last_activity_time",
        "proxy",
        "push_id",
        "refresh_interval",
        "refresh_task",
        "session_id",
        "timeout",
        "verbose",
        "watchdog_timeout",
    ]

    # ... [content truncated in this example for brevity in chat; in actual call full content is used] ...
