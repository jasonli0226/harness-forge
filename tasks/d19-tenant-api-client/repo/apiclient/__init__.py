"""A small client for the inventory API, with a fake transport for tests."""

from apiclient.auth import login, logout
from apiclient.client import ApiClient, ApiError
from apiclient.config import DEFAULT_HEADERS, ClientConfig
from apiclient.inventory import adjust_stock, list_items, low_stock
from apiclient.pagination import fetch_all, iter_pages
from apiclient.request import Request, build_request
from apiclient.retry import RetryPolicy
from apiclient.tenants import make_tenant_client
from apiclient.transport import FakeTransport, Response

__all__ = [
    "ApiClient", "ApiError", "ClientConfig", "DEFAULT_HEADERS", "FakeTransport", "Request",
    "Response", "RetryPolicy", "adjust_stock", "build_request", "fetch_all", "iter_pages",
    "list_items", "login", "logout", "low_stock", "make_tenant_client",
]
