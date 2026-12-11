"""Tests for the postcodes.io lookup."""
from unittest.mock import MagicMock, patch

import pytest
import requests

from app.services.postcode import (
    InvalidPostcodeError,
    PostcodeServiceError,
    lookup_postcode,
)


def make_response(status: int = 200, result: dict | None = None) -> MagicMock:
    """Build a fake requests response."""
    response = MagicMock()
    response.status_code = status
    response.json.return_value = {"status": status, "result": result}
    return response


COUNTY_RESULT = {
    "region": "South East",
    "admin_county": "Surrey",
    "admin_district": "Guildford",
    "codes": {"admin_county": "E10000030", "admin_district": "E07000209"},
}

UNITARY_RESULT = {
    "region": "Yorkshire and The Humber",
    "admin_county": None,
    "admin_district": "Kingston upon Hull, City of",
    "codes": {"admin_county": "E99999999", "admin_district": "E06000010"},
}


@patch("app.services.postcode.requests.get")
def test_returns_county_details(mock_get: MagicMock) -> None:
    """The county, its code and region come from the API response."""
    mock_get.return_value = make_response(result=COUNTY_RESULT)

    assert lookup_postcode("GU1 1AA") == {
        "name": "Surrey",
        "la_code": "E10000030",
        "region": "South East",
    }


@patch("app.services.postcode.requests.get")
def test_normalises_postcode_in_url(mock_get: MagicMock) -> None:
    """Spaces are removed and letters upper-cased before the request."""
    mock_get.return_value = make_response(result=COUNTY_RESULT)

    lookup_postcode("gu1 1aa")

    assert mock_get.call_args.args[0].endswith("/postcodes/GU11AA")
    assert mock_get.call_args.kwargs["timeout"] > 0


@patch("app.services.postcode.requests.get")
def test_falls_back_to_district_when_no_county(mock_get: MagicMock) -> None:
    """Unitary authorities have no county, so the district is used."""
    mock_get.return_value = make_response(result=UNITARY_RESULT)

    assert lookup_postcode("HU6 8JA") == {
        "name": "Kingston upon Hull, City of",
        "la_code": "E06000010",
        "region": "Yorkshire and The Humber",
    }


OUTCODE_CENTRE = {"longitude": -0.51, "latitude": 51.2}


@patch("app.services.postcode.requests.get")
def test_unknown_postcode_and_outcode_raises_invalid(mock_get: MagicMock) -> None:
    """Neither the postcode nor its outward code exists, so it is rejected."""
    mock_get.side_effect = [make_response(status=404), make_response(status=404)]

    with pytest.raises(InvalidPostcodeError):
        lookup_postcode("GU13 8JA")


@patch("app.services.postcode.requests.get")
def test_unknown_postcode_falls_back_to_outcode(
    mock_get: MagicMock, caplog: pytest.LogCaptureFixture
) -> None:
    """A real outward code with an unknown full postcode uses a nearby county."""
    mock_get.side_effect = [
        make_response(status=404),
        make_response(result=OUTCODE_CENTRE),
        make_response(
            result=[
                {**UNITARY_RESULT, "outcode": "HU20"},
                {**COUNTY_RESULT, "outcode": "GU5"},
            ]
        ),
    ]

    with caplog.at_level("WARNING"):
        county = lookup_postcode("GU5 9SA")

    assert county["name"] == "Surrey"
    assert mock_get.call_args_list[1].args[0].endswith("/outcodes/GU5")
    nearby_params = mock_get.call_args_list[2].kwargs["params"]
    assert nearby_params["lon"] == -0.51
    assert nearby_params["lat"] == 51.2
    assert "GU5" in caplog.text


@patch("app.services.postcode.requests.get")
def test_fallback_uses_nearest_when_no_outcode_match(mock_get: MagicMock) -> None:
    """If nobody nearby shares the outward code, the nearest postcode is used."""
    mock_get.side_effect = [
        make_response(status=404),
        make_response(result=OUTCODE_CENTRE),
        make_response(result=[{**COUNTY_RESULT, "outcode": "GU7"}]),
    ]

    assert lookup_postcode("GU3 8JL")["name"] == "Surrey"


@patch("app.services.postcode.requests.get")
def test_fallback_with_nothing_nearby_raises_service_error(
    mock_get: MagicMock,
) -> None:
    """An outward code with no postcodes nearby cannot be mapped."""
    mock_get.side_effect = [
        make_response(status=404),
        make_response(result=OUTCODE_CENTRE),
        make_response(result=None),
    ]

    with pytest.raises(PostcodeServiceError):
        lookup_postcode("GU5 9SA")


@pytest.mark.parametrize("failing_call", [1, 2])
@pytest.mark.parametrize("failure", ["network", "status"])
@patch("app.services.postcode.requests.get")
def test_fallback_failures_raise_service_error(
    mock_get: MagicMock, failing_call: int, failure: str
) -> None:
    """Network or status errors in either fallback call are an outage."""
    responses = [make_response(status=404), make_response(result=OUTCODE_CENTRE)]
    responses.append(make_response(result=[{**COUNTY_RESULT, "outcode": "GU5"}]))
    responses[failing_call] = (
        requests.ConnectionError("down")
        if failure == "network"
        else make_response(status=500)
    )
    mock_get.side_effect = responses

    with pytest.raises(PostcodeServiceError):
        lookup_postcode("GU5 9SA")


@pytest.mark.parametrize("postcode", ["", "NOTAPOSTCODE", "12345", "GU1 1AA/../x"])
@patch("app.services.postcode.requests.get")
def test_malformed_postcode_never_calls_api(
    mock_get: MagicMock, postcode: str
) -> None:
    """Obviously malformed input is rejected locally."""
    with pytest.raises(InvalidPostcodeError):
        lookup_postcode(postcode)

    mock_get.assert_not_called()


@patch("app.services.postcode.requests.get")
def test_network_error_raises_service_error(mock_get: MagicMock) -> None:
    """Connection problems are reported, not silently defaulted."""
    mock_get.side_effect = requests.ConnectionError("down")

    with pytest.raises(PostcodeServiceError):
        lookup_postcode("GU1 1AA")


@pytest.mark.parametrize("status", [429, 500, 503])
@patch("app.services.postcode.requests.get")
def test_unexpected_status_raises_service_error(
    mock_get: MagicMock, status: int
) -> None:
    """Non-200/404 responses mean the lookup service is unavailable."""
    mock_get.return_value = make_response(status=status)

    with pytest.raises(PostcodeServiceError):
        lookup_postcode("GU1 1AA")


@patch("app.services.postcode.requests.get")
def test_response_without_area_raises_service_error(mock_get: MagicMock) -> None:
    """A valid postcode with no usable area (e.g. no district) cannot be recorded."""
    mock_get.return_value = make_response(
        result={"region": None, "admin_county": None, "admin_district": None,
                "codes": {}}
    )

    with pytest.raises(PostcodeServiceError):
        lookup_postcode("GU1 1AA")
