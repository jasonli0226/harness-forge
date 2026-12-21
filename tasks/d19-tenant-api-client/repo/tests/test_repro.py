from apiclient import FakeTransport, make_tenant_client


def test_each_tenant_client_sends_its_own_tenant():
    transport = FakeTransport()
    acme = make_tenant_client("acme", transport)
    make_tenant_client("globex", transport)
    acme.get("/orders")
    assert transport.last.headers["X-Tenant"] == "acme"
