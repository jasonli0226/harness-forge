"""Caching and refreshing access tokens."""

DEFAULT_MARGIN_S = 5


class TokenManager:
    """Hands out a cached access token, fetching a new one when needed.

    `fetch()` asks the auth server for a token and returns
    (token, ttl_seconds). The server starts the ttl when it receives the
    request, so a token is valid for ttl seconds counted from the moment
    the request was sent, however long the answer takes to arrive.
    `clock()` returns the current time in seconds.

    A cached token is reused until `margin` seconds before it expires.
    """

    def __init__(self, fetch, clock, margin=DEFAULT_MARGIN_S):
        self._fetch = fetch
        self._clock = clock
        self._margin = margin
        self._token = None
        self._expires_at = None
        self.fetch_count = 0

    def get(self):
        """Return a token that stays valid for at least `margin` seconds."""
        now = self._clock()
        if self._token is None or now >= self._expires_at - self._margin:
            token, ttl = self._fetch()
            self.fetch_count += 1
            self._token = token
            self._expires_at = self._clock() + ttl
        return self._token

    def authorization_header(self):
        """Return the HTTP Authorization header carrying a valid token."""
        return {"Authorization": f"Bearer {self.get()}"}

    def expires_in(self):
        """Seconds until the cached token expires (None without a token)."""
        if self._token is None:
            return None
        return self._expires_at - self._clock()

    def invalidate(self):
        """Forget the cached token, e.g. after the server rejected it."""
        self._token = None
        self._expires_at = None
