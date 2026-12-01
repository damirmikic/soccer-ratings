import os
import unittest
from unittest import mock

from fastapi.testclient import TestClient
from starlette.requests import Request

from soccer_ratings.dashboard import create_dashboard_app
from soccer_ratings.security import (
    ADMIN_SESSION_MAX_AGE_SECONDS,
    _session_value_is_valid,
    client_ip,
    make_admin_session_value,
)


def _request(headers: dict[str, str], client=("10.0.0.9", 1234)) -> Request:
    scope = {
        "type": "http",
        "method": "GET",
        "path": "/",
        "headers": [(k.lower().encode(), v.encode()) for k, v in headers.items()],
        "client": client,
    }
    return Request(scope)


class ClientIpTests(unittest.TestCase):
    @mock.patch.dict(os.environ, {"CLIENT_IP_HEADER": "", "TRUSTED_PROXY_HOPS": ""})
    def test_spoofed_leftmost_entry_is_ignored(self) -> None:
        req = _request({"X-Forwarded-For": "1.2.3.4, 203.0.113.7"})
        self.assertEqual(client_ip(req), "203.0.113.7")

    @mock.patch.dict(os.environ, {"CLIENT_IP_HEADER": "", "TRUSTED_PROXY_HOPS": ""})
    def test_rotating_fake_ips_share_one_bucket(self) -> None:
        ips = {client_ip(_request({"X-Forwarded-For": f"9.9.9.{n}, 203.0.113.7"})) for n in range(10)}
        self.assertEqual(ips, {"203.0.113.7"})

    @mock.patch.dict(os.environ, {"CLIENT_IP_HEADER": "", "TRUSTED_PROXY_HOPS": "2"})
    def test_trusted_proxy_hops(self) -> None:
        req = _request({"X-Forwarded-For": "1.2.3.4, 198.51.100.1, 10.1.1.1"})
        self.assertEqual(client_ip(req), "198.51.100.1")

    @mock.patch.dict(os.environ, {"CLIENT_IP_HEADER": "", "TRUSTED_PROXY_HOPS": "5"})
    def test_hops_larger_than_chain_uses_leftmost(self) -> None:
        req = _request({"X-Forwarded-For": "1.2.3.4"})
        self.assertEqual(client_ip(req), "1.2.3.4")

    @mock.patch.dict(os.environ, {"CLIENT_IP_HEADER": "CF-Connecting-IP"})
    def test_configured_header_wins(self) -> None:
        req = _request({"CF-Connecting-IP": "198.51.100.5", "X-Forwarded-For": "1.2.3.4, 10.0.0.1"})
        self.assertEqual(client_ip(req), "198.51.100.5")

    @mock.patch.dict(os.environ, {"CLIENT_IP_HEADER": "", "TRUSTED_PROXY_HOPS": ""})
    def test_falls_back_to_socket_peer(self) -> None:
        self.assertEqual(client_ip(_request({})), "10.0.0.9")


class SessionCookieTests(unittest.TestCase):
    def test_cookie_does_not_contain_token(self) -> None:
        value = make_admin_session_value("super-secret-token")
        self.assertNotIn("super-secret-token", value)
        self.assertTrue(_session_value_is_valid(value, "super-secret-token"))

    def test_rotated_token_invalidates_session(self) -> None:
        value = make_admin_session_value("old")
        self.assertFalse(_session_value_is_valid(value, "new"))

    def test_expired_session_rejected(self) -> None:
        value = make_admin_session_value("secret", now=1_000_000)
        self.assertTrue(_session_value_is_valid(value, "secret", now=1_000_000 + 60))
        self.assertFalse(
            _session_value_is_valid(value, "secret", now=1_000_000 + ADMIN_SESSION_MAX_AGE_SECONDS + 1)
        )

    def test_tampered_expiry_rejected(self) -> None:
        value = make_admin_session_value("secret", now=1_000_000)
        _, signature = value.split(".")
        self.assertFalse(_session_value_is_valid(f"9999999999.{signature}", "secret", now=1_000_000))

    def test_garbage_rejected(self) -> None:
        for value in ("", "secret", "abc.def", ".", "123."):
            self.assertFalse(_session_value_is_valid(value, "secret"), value)

    @mock.patch.dict(os.environ, {"ADMIN_TOKEN": "secret"})
    def test_raw_token_as_cookie_no_longer_accepted(self) -> None:
        client = TestClient(create_dashboard_app(), base_url="https://testserver")
        client.cookies.set("admin_session", "secret")
        response = client.post("/api/refresh")
        self.assertEqual(response.status_code, 401)

    @mock.patch.dict(os.environ, {"ADMIN_TOKEN": "secret"})
    def test_login_cookie_is_signed_value(self) -> None:
        client = TestClient(create_dashboard_app(), base_url="https://testserver")
        response = client.post("/admin/login", data={"admin_token": "secret"}, follow_redirects=False)
        self.assertEqual(response.status_code, 303)
        cookie = client.cookies.get("admin_session")
        self.assertIsNotNone(cookie)
        self.assertNotEqual(cookie, "secret")
        self.assertTrue(_session_value_is_valid(cookie, "secret"))


class QueryTokenTests(unittest.TestCase):
    @mock.patch.dict(os.environ, {"ADMIN_TOKEN": "secret"})
    def test_query_param_token_rejected(self) -> None:
        client = TestClient(create_dashboard_app())
        response = client.post("/api/league-history/build?league_url=/x/&admin_token=secret")
        self.assertEqual(response.status_code, 401)

    @mock.patch.dict(os.environ, {"ADMIN_TOKEN": "secret"})
    def test_header_token_still_accepted(self) -> None:
        client = TestClient(create_dashboard_app())
        with mock.patch(
            "soccer_ratings.services.DashboardServices.build_history_cache", return_value={"ok": True}
        ):
            response = client.post(
                "/api/league-history/build?league_url=/x/", headers={"X-Admin-Token": "secret"}
            )
        self.assertEqual(response.status_code, 200)


if __name__ == "__main__":
    unittest.main()
