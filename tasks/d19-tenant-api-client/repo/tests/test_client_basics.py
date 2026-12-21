import pytest

from apiclient import (
    ApiClient, ApiError, ClientConfig, FakeTransport, Response, RetryPolicy, adjust_stock,
    build_request, fetch_all,
)

BASE = "https://api.example"


def test_build_request_encodes_params_sorted():
    req = build_request(ClientConfig(BASE, {"Accept": "text/plain"}), "get", "/items", {"b": "2", "a": "1"})
    assert (req.method, req.url) == ("GET", "https://api.example/items?a=1&b=2")
    assert req.headers == {"Accept": "text/plain"}


def test_get_cannot_have_body():
    with pytest.raises(ValueError):
        build_request(ClientConfig(BASE, {}), "GET", "/x", body={"a": 1})


def test_retry_on_503_then_success():
    transport = FakeTransport()
    transport.queue(Response(503), Response(200, {"ok": True}))
    slept = []
    client = ApiClient(ClientConfig(BASE, {}), transport, RetryPolicy(3, 0.5), slept.append)
    assert client.get("/health") == {"ok": True}
    assert (len(transport.sent), slept) == (2, [0.5])


def test_error_status_raises():
    transport = FakeTransport()
    transport.queue(Response(404, {"error": "no such item"}))
    with pytest.raises(ApiError, match="no such item"):
        ApiClient(ClientConfig(BASE, {}), transport).get("/items/x")


def test_fetch_all_follows_cursor():
    transport = FakeTransport()
    transport.queue(Response(200, {"items": [{"sku": "a"}], "next": "c2"}),
                    Response(200, {"items": [{"sku": "b"}]}))
    client = ApiClient(ClientConfig(BASE, {}), transport)
    assert fetch_all(client, "/items", 1) == [{"sku": "a"}, {"sku": "b"}]
    assert transport.sent[1].url.endswith("cursor=c2&limit=1")


def test_adjust_stock_requires_reason():
    with pytest.raises(ValueError, match="reason"):
        adjust_stock(ApiClient(ClientConfig(BASE, {}), FakeTransport()), "a", 5, " ")
