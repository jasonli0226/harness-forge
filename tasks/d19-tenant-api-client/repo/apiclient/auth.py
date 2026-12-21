"""Logging a client in and out."""

from __future__ import annotations

from apiclient.client import ApiClient

AUTH_HEADER = "Authorization"


def login(client: ApiClient, username: str, password: str) -> str:
    """Exchange credentials for a token and attach it to the client's requests."""
    body = client.post("/auth/token", {"username": username, "password": password})
    token = body.get("token")
    if not token:
        raise ValueError("login response has no token")
    client.config.headers[AUTH_HEADER] = f"Bearer {token}"
    return token


def logout(client: ApiClient) -> None:
    """Stop sending this client's token. Other clients are not affected."""
    client.config.headers.pop(AUTH_HEADER, None)
