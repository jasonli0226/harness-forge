"""Clients for individual tenants."""

from __future__ import annotations

from apiclient.client import ApiClient
from apiclient.config import ClientConfig
from apiclient.transport import FakeTransport

TENANT_HEADER = "X-Tenant"
DEFAULT_BASE_URL = "https://api.inventory.example"


def make_tenant_client(tenant: str, transport: FakeTransport,
                       base_url: str = DEFAULT_BASE_URL) -> ApiClient:
    """A client whose every request names `tenant` in the X-Tenant header."""
    if not tenant or not tenant.isidentifier():
        raise ValueError(f"bad tenant name {tenant!r}")
    config = ClientConfig(base_url)
    config.headers[TENANT_HEADER] = tenant
    return ApiClient(config, transport)
