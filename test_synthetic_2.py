"""Synthetic regression tests for HEAD request redirect behavior.

These tests verify that HEAD requests correctly follow redirects when
``allow_redirects=True`` is explicitly passed by the caller. The library
should respect the caller's explicit choice and not override it with
internal defaults.
"""

import pytest

import requests
from requests.compat import urljoin


def prepare_url(value):
    httpbin_url = value.url.rstrip("/") + "/"

    def inner(*suffix):
        return urljoin(httpbin_url, "/".join(suffix))

    return inner


@pytest.fixture
def httpbin_url(httpbin):
    return prepare_url(httpbin)


class TestHeadRedirectBehavior:
    """Tests for HEAD requests with explicit allow_redirects=True."""

    def test_head_follows_redirects_when_explicitly_enabled(self, httpbin_url):
        """HEAD request with allow_redirects=True should follow redirects
        and return the final response (200), not the intermediate redirect."""
        r = requests.head(httpbin_url("status", "301"), allow_redirects=True)
        assert r.status_code == 200
        assert r.history[0].status_code == 301

    def test_head_preserves_method_on_redirect(self, httpbin_url):
        """HEAD method must be preserved through redirects — it should
        not be changed to GET."""
        r = requests.head(httpbin_url("status", "302"), allow_redirects=True)
        assert r.status_code == 200
        assert r.request.method == "HEAD"

    def test_head_303_redirect_preserves_method(self, httpbin_url):
        """HEAD method should be preserved even on 303 redirects (which
        change POST to GET but must leave HEAD alone)."""
        r = requests.head(httpbin_url("status", "303"), allow_redirects=True)
        assert r.status_code == 200
        assert r.request.method == "HEAD"
        assert r.history[0].status_code == 303

    def test_head_default_no_redirect(self, httpbin_url):
        """HEAD request without explicit allow_redirects should NOT follow
        redirects (the default is False for HEAD)."""
        r = requests.head(httpbin_url("status", "301"))
        assert r.status_code == 301
        assert r.history == []

    def test_request_head_explicit_redirects(self, httpbin_url):
        """Using requests.request('HEAD', ..., allow_redirects=True) should
        also respect the explicit parameter."""
        r = requests.request(
            "HEAD", httpbin_url("status", "302"), allow_redirects=True
        )
        assert r.status_code == 200
        assert r.request.method == "HEAD"
        assert len(r.history) >= 1

    def test_head_redirect_has_correct_history(self, httpbin_url):
        """When HEAD follows redirects, the history chain should be
        correctly populated."""
        r = requests.head(httpbin_url("status", "301"), allow_redirects=True)
        assert len(r.history) >= 1
        assert r.history[0].is_redirect
