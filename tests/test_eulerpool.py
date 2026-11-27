import base64
import gzip
import json
import pytest
import pandas as pd
from unittest import mock
from financial_data_query.sources.eulerpool import (
    EulerpoolFetcher, _decrypt_response, _rotate_ipv6, _BLOCKED_STATUS_CODES,
)
from financial_data_query.errors import FetchError
from cryptography.hazmat.primitives.ciphers.aead import AESGCM


@pytest.fixture
def fetcher():
    return EulerpoolFetcher()


def _encrypt(json_str: str) -> tuple[bytes, bytes]:
    """Encrypt a JSON string with the shared Eulerpool AES-256 key."""
    key = base64.b64decode("AEJjpXWkQ6WzQ/cjb+Xlg4p0lwy1bVlOlQ2pL/xmA0I=")
    compressed = gzip.compress(json_str.encode("utf-8"))
    iv = b"\x00" * 16
    return iv, AESGCM(key).encrypt(iv, compressed, None)


def _build_encrypted_payload(timestamps_values, data_type="monthly"):
    """Build a current-format Eulerpool response: JSON envelope."""
    json_str = json.dumps({data_type: timestamps_values})
    iv, ciphertext = _encrypt(json_str)
    envelope = {
        "iv": base64.b64encode(iv).decode(),
        "salt": base64.b64encode(b"\x11" * 16).decode(),
        "ciphertext": base64.b64encode(ciphertext).decode(),
    }
    return json.dumps(envelope).encode("utf-8")


def _build_legacy_payload(timestamps_values, data_type="monthly"):
    """Build a legacy-format Eulerpool response: raw binary envelope."""
    json_str = json.dumps({data_type: timestamps_values})
    iv, ciphertext = _encrypt(json_str)
    return b"\x00" * 16 + iv + ciphertext


class TestEulerpoolFetcher:
    def test_source_name(self, fetcher):
        assert fetcher.source_name == "eulerpool"

    def test_fetches_full_data(self, fetcher):
        assert fetcher._fetches_full_data is True

    def test_fetch_returns_dataframe(self, fetcher):
        records = [
            [1325376000000, 50.3],
            [1328054400000, 51.2],
        ]
        payload = _build_encrypted_payload(records)

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.content = payload
            result = fetcher.fetch("ism_mfg_deliveries")

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2
        assert isinstance(result.index, pd.DatetimeIndex)
        assert "value" in result.columns
        assert result["value"].iloc[0] == 50.3
        assert result["value"].iloc[1] == 51.2

    def test_fetch_uses_browser_impersonation(self, fetcher):
        """Cloudflare challenges non-browser TLS fingerprints, so requests
        must go through curl_cffi with a Chrome impersonation."""
        records = [[1325376000000, 50.3]]
        payload = _build_encrypted_payload(records)

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.content = payload
            fetcher.fetch("ism_mfg_deliveries")

            assert mock_get.call_args.kwargs.get("impersonate") == "chrome"

    def test_fetch_sends_referer(self, fetcher):
        """The API expects browser-like headers with a same-site Referer."""
        records = [[1325376000000, 50.3]]
        payload = _build_encrypted_payload(records)

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.content = payload
            fetcher.fetch("ism_mfg_deliveries")

            headers = mock_get.call_args.kwargs.get("headers") or mock_get.call_args[0][1]
            assert "eulerpool.com" in headers["Referer"]

    def test_fetch_rotates_on_blocked(self, fetcher):
        """When blocked (403/429/503), should rotate IPv6 and retry."""
        records = [[1325376000000, 50.3]]
        payload = _build_encrypted_payload(records)

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            # First call: blocked, second call: success
            mock_get.side_effect = [
                mock.MagicMock(status_code=403, content=b"blocked"),
                mock.MagicMock(status_code=200, content=payload),
            ]
            with mock.patch("financial_data_query.sources.eulerpool._rotate_ipv6", return_value=True) as mock_rot:
                with mock.patch("financial_data_query.sources.eulerpool.time.sleep"):
                    result = fetcher.fetch("ism_mfg_deliveries")

            assert mock_rot.call_count == 1
            assert len(result) == 1

    def test_fetch_rotates_on_502(self, fetcher):
        """When server returns 502, should rotate IPv6 and retry."""
        records = [[1325376000000, 50.3]]
        payload = _build_encrypted_payload(records)

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.side_effect = [
                mock.MagicMock(status_code=502, content=b"bad gateway", raise_for_status=lambda: None),
                mock.MagicMock(status_code=200, content=payload),
            ]
            with mock.patch("financial_data_query.sources.eulerpool._rotate_ipv6", return_value=True) as mock_rot:
                with mock.patch("financial_data_query.sources.eulerpool.time.sleep"):
                    result = fetcher.fetch("ism_mfg_deliveries")

            assert mock_rot.call_count == 1
            assert len(result) == 1

    def test_fetch_blocked_after_max_rotations(self, fetcher):
        """After max rotations, should raise FetchError on persistent block."""
        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.return_value.status_code = 403
            mock_get.return_value.content = b"blocked"
            with mock.patch("financial_data_query.sources.eulerpool._rotate_ipv6", return_value=True):
                with mock.patch("financial_data_query.sources.eulerpool.time.sleep"):
                    with pytest.raises(FetchError, match="Blocked by eulerpool"):
                        fetcher.fetch("ism_mfg_deliveries")

    def test_blocked_status_codes(self):
        """Verify blocked status codes are defined."""
        assert 403 in _BLOCKED_STATUS_CODES
        assert 429 in _BLOCKED_STATUS_CODES
        assert 503 in _BLOCKED_STATUS_CODES

    def test_fetch_invalid_symbol_raises(self, fetcher):
        with pytest.raises(FetchError, match="Invalid symbol"):
            fetcher.fetch("nonexistent")

    def test_fetch_api_error_raises(self, fetcher):
        from curl_cffi.requests.exceptions import ConnectionError as CurlConnectionError

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.side_effect = CurlConnectionError("connection refused")
            with pytest.raises(FetchError):
                fetcher.fetch("ism_mfg_deliveries")

    def test_decrypt_response(self):
        """Current wire format: JSON envelope {iv, salt, ciphertext}."""
        records = [[1325376000000, 50.3]]
        payload = _build_encrypted_payload(records)

        json_str = _decrypt_response(payload)
        data = json.loads(json_str)
        assert data["monthly"] == records

    def test_decrypt_response_legacy_binary(self):
        """Legacy wire format: [16B header][16B iv][ciphertext + tag]."""
        records = [[1325376000000, 50.3]]
        payload = _build_legacy_payload(records)

        json_str = _decrypt_response(payload)
        data = json.loads(json_str)
        assert data["monthly"] == records

    def test_decrypt_response_too_short(self):
        with pytest.raises(FetchError, match="too short"):
            _decrypt_response(b"\x00" * 10)

    def test_batch_fetch_adds_delay(self, fetcher):
        records = [[1325376000000, 50.3]]
        payload = _build_encrypted_payload(records)

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.content = payload

            with mock.patch("financial_data_query.sources.eulerpool.time.sleep") as mock_sleep:
                fetcher.batch_fetch(["ism_mfg_deliveries", "ism_mfg_new_orders"])

                assert mock_sleep.call_count == 1
                call_args = mock_sleep.call_args[0][0]
                assert 8 <= call_args <= 15

    def test_fetch_frequency_mapping(self, fetcher):
        records = [[1325376000000, 50.3]]
        payload_daily = _build_encrypted_payload(records, "daily")
        payload_monthly = _build_encrypted_payload(records, "monthly")

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.content = payload_daily

            fetcher.fetch("ism_mfg_deliveries", frequency="daily")
            url = mock_get.call_args[0][0]
            assert "type=daily" in url

            mock_get.return_value.content = payload_monthly
            fetcher.fetch("ism_mfg_deliveries", frequency="monthly")
            url = mock_get.call_args[0][0]
            assert "type=monthly" in url

    def test_fetch_empty_data_raises(self, fetcher):
        payload = _build_encrypted_payload([])

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.content = payload
            with pytest.raises(FetchError, match="Empty"):
                fetcher.fetch("ism_mfg_deliveries")

    def test_fetch_missing_key_in_response_raises(self, fetcher):
        payload = _build_encrypted_payload([[1325376000000, 50.3]], data_type="weekly")

        with mock.patch("financial_data_query.sources.eulerpool.curl_requests.get") as mock_get:
            mock_get.return_value.status_code = 200
            mock_get.return_value.content = payload
            with pytest.raises(FetchError, match="No 'monthly' data"):
                fetcher.fetch("ism_mfg_deliveries")

    def test_symbol_map_contains_expected_symbols(self):
        from financial_data_query.sources.eulerpool import _SYMBOL_MAP

        expected = [
            "ism_mfg_deliveries",
            "ism_mfg_business_activity",
            "ism_mfg_new_orders",
            "ism_mfg_employment",
            "ism_mfg_inventory",
            "ism_mfg_prices",
            "ism_svc_business_activity",
            "ism_svc_new_orders",
            "ism_svc_employment",
            "ind_production_yoy",
            "business_confidence",
        ]
        for sym in expected:
            assert sym in _SYMBOL_MAP

    def test_rotate_ipv6_success(self):
        with mock.patch("financial_data_query.sources.eulerpool.subprocess.run") as mock_run:
            with mock.patch("financial_data_query.sources.eulerpool.time.sleep"):
                result = _rotate_ipv6("enp1s0")
                assert result is True
                calls = mock_run.call_args_list
                assert len(calls) == 2
                # First call: disconnect
                first_cmd = calls[0][0][0]
                assert "disconnect" in first_cmd
                # Second call: connect
                second_cmd = calls[1][0][0]
                assert "connect" in second_cmd

    def test_rotate_ipv6_failure(self):
        with mock.patch("financial_data_query.sources.eulerpool.subprocess.run", side_effect=Exception("error")):
            result = _rotate_ipv6("enp1s0")
            assert result is False
