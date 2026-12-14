import requests
from unittest.mock import patch, Mock
import adzuna_client
from adzuna_client import make_api_request


def test_rate_limit_handling():

    mock_response = Mock()
    mock_response.status_code = 429

    mock_response.raise_for_status.side_effect = (
        requests.exceptions.HTTPError(
            response=mock_response
        )
    )

    with patch(
        "adzuna_client.requests.get",
        return_value=mock_response
    ):
        result = make_api_request(
            "https://example.com/jobs",
            {}
        )

    assert result is None

    print("Rate limit handling test passed!")



def test_timeout_handling():

    with patch(
        "adzuna_client.requests.get",
        side_effect=requests.exceptions.Timeout
    ):
        result = make_api_request(
            "https://example.com/jobs",
            {}
        )

    assert result is None

    print("Timeout handling test passed!")





def test_missing_credentials(capsys):

    with patch.object(adzuna_client, "ADZUNA_APP_ID", None), \
         patch.object(adzuna_client, "ADZUNA_APP_KEY", None):

        adzuna_client.test_connection()

    captured = capsys.readouterr()

    assert "Missing Adzuna credentials." in captured.out

    print("Missing credentials test passed!")