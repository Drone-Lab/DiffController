"""Validated controller REST endpoint and credential configuration."""

import os
from urllib.parse import urlsplit


def rest_base_url(environment_name, default):
    value = os.getenv(environment_name, default).rstrip("/")
    parsed = urlsplit(value)
    if parsed.scheme not in ("http", "https") or not parsed.netloc:
        raise ValueError(
            "{} must be an absolute HTTP(S) URL".format(environment_name)
        )
    if parsed.path not in ("", "/") or parsed.query or parsed.fragment:
        raise ValueError("{} must not include a path, query, or fragment".format(environment_name))
    return value


def basic_auth(environment_name, default_username, default_password):
    value = os.getenv(environment_name)
    if value is None:
        return (default_username, default_password)
    username, separator, password = value.partition(":")
    if not separator or not username or not password:
        raise ValueError("{} must use username:password format".format(environment_name))
    return (username, password)
