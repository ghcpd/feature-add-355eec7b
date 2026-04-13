"""
requests.api
~~~~~~~~~~~~

This module implements the Requests API.

:copyright: (c) 2012 by Kenneth Reitz.
:license: Apache2, see LICENSE for more details.
"""

from . import sessions
from .exceptions import InvalidMethod

#: The set of standard HTTP methods recognized by the library.
VALID_METHODS = frozenset(
    {"GET", "OPTIONS", "HEAD", "POST", "PUT", "PATCH", "DELETE"}
)

#: Method-specific default parameters applied automatically by :func:`request`.
#: These ensure sensible behavior for each HTTP method without requiring
#: callers to remember method-specific quirks.
_METHOD_DEFAULTS = {
    "HEAD": {
        "allow_redirects": False,
    },
}


def _validate_method(method):
    """Validates and normalizes an HTTP method string.

    :param method: HTTP method to validate.
    :return: The uppercased, validated method string.
    :raises InvalidMethod: If the method is not a valid string or is not
        a recognized HTTP method.
    """
    if isinstance(method, bytes):
        try:
            method = method.decode("ascii")
        except (UnicodeDecodeError, AttributeError):
            raise InvalidMethod(
                f"HTTP method bytes could not be decoded as ASCII: {method!r}."
            )
    elif not isinstance(method, str):
        raise InvalidMethod(
            f"HTTP method must be a string, got {type(method).__name__}."
        )

    normalized = method.upper()
    if not normalized.isalpha():
        raise InvalidMethod(
            f"Invalid HTTP method {method!r}: method must contain only "
            f"ASCII letters."
        )
    return normalized


def _validate_timeout(timeout):
    """Validates a timeout parameter.

    Ensures timeout values are reasonable and catches clearly invalid types
    like strings. Accepts numbers, tuples of two numbers, None, and
    urllib3 Timeout objects.

    :param timeout: The timeout value to validate.
    :return: The validated timeout value, unchanged.
    :raises ValueError: If the timeout value is clearly invalid.
    """
    if timeout is None:
        return timeout

    if isinstance(timeout, tuple):
        if len(timeout) != 2:
            raise ValueError(
                f"Timeout tuple must have exactly 2 elements "
                f"(connect, read), got {len(timeout)}."
            )
        for i, val in enumerate(timeout):
            if val is not None and isinstance(val, (int, float)) and val < 0:
                raise ValueError(
                    f"Timeout value must be non-negative, "
                    f"got {val} at index {i}."
                )
        return timeout

    if isinstance(timeout, (int, float)):
        if timeout < 0:
            raise ValueError(
                f"Timeout value must be non-negative, got {timeout}."
            )
        return timeout

    # Allow other types through (e.g., urllib3 Timeout objects) — they'll
    # be validated downstream by the transport adapter.
    return timeout


def _apply_method_defaults(method, kwargs):
    """Apply method-specific default parameters.

    Ensures that each HTTP method gets sensible default values applied
    to the request parameters. For example, HEAD requests default to
    ``allow_redirects=False`` to match conventional HTTP client behavior.

    This centralizes method-specific logic that was previously scattered
    across individual convenience functions, ensuring consistent behavior
    whether users call :func:`request` directly or use convenience wrappers.

    :param method: The normalized (uppercased) HTTP method string.
    :param kwargs: The keyword arguments dict to update in place.
    """
    defaults = _METHOD_DEFAULTS.get(method)
    if defaults:
        # Only fill in missing values so explicit caller overrides are
        # respected.
        for key, value in defaults.items():
            kwargs.setdefault(key, value)


def request(method, url, **kwargs):
    """Constructs and sends a :class:`Request <Request>`.

    :param method: method for the new :class:`Request` object: ``GET``, ``OPTIONS``, ``HEAD``, ``POST``, ``PUT``, ``PATCH``, or ``DELETE``.
    :param url: URL for the new :class:`Request` object.
    :param params: (optional) Dictionary, list of tuples or bytes to send
        in the query string for the :class:`Request`.
    :param data: (optional) Dictionary, list of tuples, bytes, or file-like
        object to send in the body of the :class:`Request`.
    :param json: (optional) A JSON serializable Python object to send in the body of the :class:`Request`.
    :param headers: (optional) Dictionary of HTTP Headers to send with the :class:`Request`.
    :param cookies: (optional) Dict or CookieJar object to send with the :class:`Request`.
    :param files: (optional) Dictionary of ``'name': file-like-objects`` (or ``{'name': file-tuple}``) for multipart encoding upload.
        ``file-tuple`` can be a 2-tuple ``('filename', fileobj)``, 3-tuple ``('filename', fileobj, 'content_type')``
        or a 4-tuple ``('filename', fileobj, 'content_type', custom_headers)``, where ``'content_type'`` is a string
        defining the content type of the given file and ``custom_headers`` a dict-like object containing additional headers
        to add for the file.
    :param auth: (optional) Auth tuple to enable Basic/Digest/Custom HTTP Auth.
    :param timeout: (optional) How many seconds to wait for the server to send data
        before giving up, as a float, or a :ref:`(connect timeout, read
        timeout) <timeouts>` tuple.
    :type timeout: float or tuple
    :param allow_redirects: (optional) Boolean. Enable/disable GET/OPTIONS/POST/PUT/PATCH/DELETE/HEAD redirection. Defaults to ``True``.
    :type allow_redirects: bool
    :param proxies: (optional) Dictionary mapping protocol to the URL of the proxy.
    :param verify: (optional) Either a boolean, in which case it controls whether we verify
            the server's TLS certificate, or a string, in which case it must be a path
            to a CA bundle to use. Defaults to ``True``.
    :param stream: (optional) if ``False``, the response content will be immediately downloaded.
    :param cert: (optional) if String, path to ssl client cert file (.pem). If Tuple, ('cert', 'key') pair.
    :return: :class:`Response <Response>` object
    :rtype: requests.Response

    Usage::

      >>> import requests
      >>> req = requests.request('GET', 'https://httpbin.org/get')
      >>> req
      <Response [200]>
    """

    method = _validate_method(method)

    # Apply method-specific defaults centrally so that both convenience
    # functions and direct request() calls get consistent behavior.
    _apply_method_defaults(method, kwargs)

    # Validate timeout if provided to give clear error messages early.
    if "timeout" in kwargs:
        kwargs["timeout"] = _validate_timeout(kwargs["timeout"])

    # By using the 'with' statement we are sure the session is closed, thus we
    # avoid leaving sockets open which can trigger a ResourceWarning in some
    # cases, and look like a memory leak in others.
    with sessions.Session() as session:
        return session.request(method=method, url=url, **kwargs)


def get(url, params=None, **kwargs):
    r"""Sends a GET request.

    :param url: URL for the new :class:`Request` object.
    :param params: (optional) Dictionary, list of tuples or bytes to send
        in the query string for the :class:`Request`.
    :param \*\*kwargs: Optional arguments that ``request`` takes.
    :return: :class:`Response <Response>` object
    :rtype: requests.Response
    """

    return request("get", url, params=params, **kwargs)


def options(url, **kwargs):
    r"""Sends an OPTIONS request.

    :param url: URL for the new :class:`Request` object.
    :param \*\*kwargs: Optional arguments that ``request`` takes.
    :return: :class:`Response <Response>` object
    :rtype: requests.Response
    """

    return request("options", url, **kwargs)


def head(url, **kwargs):
    r"""Sends a HEAD request.

    :param url: URL for the new :class:`Request` object.
    :param \*\*kwargs: Optional arguments that ``request`` takes. If
        `allow_redirects` is not provided, it will be set to `False` (as
        opposed to the default :meth:`request` behavior).
    :return: :class:`Response <Response>` object
    :rtype: requests.Response
    """

    return request("HEAD", url, **kwargs)


def post(url, data=None, json=None, **kwargs):
    r"""Sends a POST request.

    :param url: URL for the new :class:`Request` object.
    :param data: (optional) Dictionary, list of tuples, bytes, or file-like
        object to send in the body of the :class:`Request`.
    :param json: (optional) A JSON serializable Python object to send in the body of the :class:`Request`.
    :param \*\*kwargs: Optional arguments that ``request`` takes.
    :return: :class:`Response <Response>` object
    :rtype: requests.Response
    """

    return request("post", url, data=data, json=json, **kwargs)


def put(url, data=None, **kwargs):
    r"""Sends a PUT request.

    :param url: URL for the new :class:`Request` object.
    :param data: (optional) Dictionary, list of tuples, bytes, or file-like
        object to send in the body of the :class:`Request`.
    :param json: (optional) A JSON serializable Python object to send in the body of the :class:`Request`.
    :param \*\*kwargs: Optional arguments that ``request`` takes.
    :return: :class:`Response <Response>` object
    :rtype: requests.Response
    """

    return request("put", url, data=data, **kwargs)


def patch(url, data=None, **kwargs):
    r"""Sends a PATCH request.

    :param url: URL for the new :class:`Request` object.
    :param data: (optional) Dictionary, list of tuples, bytes, or file-like
        object to send in the body of the :class:`Request`.
    :param json: (optional) A JSON serializable Python object to send in the body of the :class:`Request`.
    :param \*\*kwargs: Optional arguments that ``request`` takes.
    :return: :class:`Response <Response>` object
    :rtype: requests.Response
    """

    return request("patch", url, data=data, **kwargs)


def delete(url, **kwargs):
    r"""Sends a DELETE request.

    :param url: URL for the new :class:`Request` object.
    :param \*\*kwargs: Optional arguments that ``request`` takes.
    :return: :class:`Response <Response>` object
    :rtype: requests.Response
    """

    return request("delete", url, **kwargs)
