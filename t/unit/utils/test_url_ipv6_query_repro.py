"""
Regression test: as_url() and sanitize_url() must bracket IPv6 literal hosts
rather than percent-encoding colons (e.g. %3A%3A1) and must preserve query
parameters instead of silently dropping them.
"""
from __future__ import annotations

from kombu.utils.url import as_url, parse_url, sanitize_url


def test_sanitize_url_preserves_ipv6_host_brackets():
    url = "amqp://user:secret@[::1]:5672/vhost"
    sanitized = sanitize_url(url)
    assert sanitized == "amqp://user:**@[::1]:5672/vhost"
    parsed = parse_url(sanitized)
    assert parsed["hostname"] == "::1"
    assert parsed["port"] == 5672
    assert parsed["virtual_host"] == "vhost"


def test_as_url_and_sanitize_url_preserve_query_parameters():
    url = "amqps://user:secret@broker.example:5671/vhost?ssl_cert_reqs=required&heartbeat=30"
    sanitized = sanitize_url(url)
    assert sanitized == "amqps://user:**@broker.example:5671/vhost?ssl_cert_reqs=required&heartbeat=30"
    assert as_url("amqps", "broker.example", 5671, "u", "p", "v", query={"a": "1"}) == (
        "amqps://u:p@broker.example:5671/v?a=1"
    )
