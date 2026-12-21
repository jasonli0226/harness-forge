from apiclient import (
    DEFAULT_HEADERS, ApiClient, ClientConfig, FakeTransport, Response, login, logout, make_tenant_client,
)

BASE = "https://api.example"
DEFAULTS = {"Accept": "application/json", "User-Agent": "inventory-client/2.3"}


def _logged_in(transport, token):
    client = ApiClient(ClientConfig(BASE), transport)
    transport.queue(Response(200, {"token": token}))
    login(client, "user", "pw")
    return client


def test_tenant_clients_do_not_change_defaults():
    make_tenant_client("acme", FakeTransport())
    assert DEFAULT_HEADERS == DEFAULTS


def test_login_does_not_leak_to_anonymous_client():
    transport = FakeTransport()
    anonymous = ApiClient(ClientConfig(BASE), transport)
    _logged_in(transport, "t-alice")
    anonymous.get("/health")
    assert "Authorization" not in transport.last.headers
    assert transport.last.headers == DEFAULTS


def test_logout_of_one_client_keeps_the_other_logged_in():
    transport = FakeTransport()
    alice = _logged_in(transport, "t-alice")
    bob = _logged_in(transport, "t-bob")
    logout(bob)
    alice.get("/me")
    assert transport.last.headers["Authorization"] == "Bearer t-alice"


def test_tenant_client_headers_include_defaults():
    transport = FakeTransport()
    make_tenant_client("acme", transport).get("/orders")
    assert transport.last.headers == {**DEFAULTS, "X-Tenant": "acme"}


def test_explicit_headers_are_copied():
    mine = {"Accept": "text/csv"}
    config = ClientConfig(BASE, mine)
    config.headers["X-Debug"] = "1"
    assert mine == {"Accept": "text/csv"}
