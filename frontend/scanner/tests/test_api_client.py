from unittest import mock

import requests
from django.test import SimpleTestCase

from scanner import api_client

VALID = {"count": 1, "total_amount": 85400.0, "receipts": [{"id": 1, "merchant": "X", "date": "2026-11-30", "total_amount": 85400.0}]}


def fake_response(status=200, payload=None, json_error=False):
    response = mock.Mock()
    response.status_code = status
    if json_error:
        response.json.side_effect = ValueError("no json")
    else:
        response.json.return_value = payload
    return response


class GetSummaryTests(SimpleTestCase):
    @mock.patch("scanner.api_client.requests.get")
    def test_ok_returns_data_and_calls_right_url(self, get):
        get.return_value = fake_response(200, VALID)
        data = api_client.get_summary(base_url="http://api.test/", timeout=3)
        self.assertEqual(data["count"], 1)
        get.assert_called_once_with("http://api.test/api/v1/receipts/summary", timeout=3)

    @mock.patch("scanner.api_client.requests.get", side_effect=requests.Timeout())
    def test_timeout_becomes_api_error(self, _get):
        with self.assertRaisesMessage(api_client.ApiError, "tardó"):
            api_client.get_summary(base_url="http://api.test")

    @mock.patch("scanner.api_client.requests.get", side_effect=requests.ConnectionError())
    def test_connection_error_becomes_api_error(self, _get):
        with self.assertRaisesMessage(api_client.ApiError, "No se pudo conectar"):
            api_client.get_summary(base_url="http://api.test")

    @mock.patch("scanner.api_client.requests.get")
    def test_non_200_becomes_api_error(self, get):
        get.return_value = fake_response(500, {})
        with self.assertRaisesMessage(api_client.ApiError, "500"):
            api_client.get_summary(base_url="http://api.test")

    @mock.patch("scanner.api_client.requests.get")
    def test_invalid_json_becomes_api_error(self, get):
        get.return_value = fake_response(200, json_error=True)
        with self.assertRaisesMessage(api_client.ApiError, "JSON"):
            api_client.get_summary(base_url="http://api.test")

    @mock.patch("scanner.api_client.requests.get")
    def test_unexpected_shape_becomes_api_error(self, get):
        get.return_value = fake_response(200, {"hola": 1})
        with self.assertRaisesMessage(api_client.ApiError, "formato"):
            api_client.get_summary(base_url="http://api.test")
