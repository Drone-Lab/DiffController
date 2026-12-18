"""Shared HTTP client settings for controller REST API collection."""

import os

import requests


CONNECT_TIMEOUT_ENV = "DIFFCONTROLLER_REST_CONNECT_TIMEOUT"
READ_TIMEOUT_ENV = "DIFFCONTROLLER_REST_READ_TIMEOUT"
DEFAULT_CONNECT_TIMEOUT = 3.05
DEFAULT_READ_TIMEOUT = 10.0


class RESTRequestError(RuntimeError):
    """A controller REST request failed or returned an error response."""


def _timeout_from_env(name, default):
    value = os.getenv(name)
    if value is None:
        return default

    try:
        timeout = float(value)
    except ValueError as exc:
        raise ValueError("{} must be a number".format(name)) from exc

    if timeout <= 0:
        raise ValueError("{} must be greater than zero".format(name))
    return timeout


def configured_timeout():
    """Return the configured ``(connect, read)`` timeout tuple."""

    return (
        _timeout_from_env(CONNECT_TIMEOUT_ENV, DEFAULT_CONNECT_TIMEOUT),
        _timeout_from_env(READ_TIMEOUT_ENV, DEFAULT_READ_TIMEOUT),
    )


def request(method, url, **kwargs):
    """Issue a REST request with bounded waits and transport error handling."""

    check_status = kwargs.pop("check_status", False)
    if kwargs.get("timeout") is None:
        kwargs["timeout"] = configured_timeout()
    try:
        response = requests.request(method, url=url, **kwargs)
        if check_status:
            response.raise_for_status()
    except requests.RequestException as exc:
        raise RESTRequestError(
            "{} {} failed: {}".format(method.upper(), url, exc)
        ) from exc
    return response


def get(url, **kwargs):
    return request("GET", url, **kwargs)
