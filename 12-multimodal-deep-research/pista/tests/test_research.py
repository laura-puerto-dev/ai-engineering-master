from unittest.mock import Mock, call

import httpx2
import pytest
import research
from openai import APITimeoutError


@pytest.fixture
def mock_client(monkeypatch: pytest.MonkeyPatch) -> Mock:
    client = Mock()
    monkeypatch.setattr(research, "client", client)
    return client


@pytest.fixture
def mock_get(monkeypatch: pytest.MonkeyPatch) -> Mock:
    get = Mock()
    monkeypatch.setattr(research, "get_research", get)
    return get


@pytest.fixture
def mock_sleep(monkeypatch: pytest.MonkeyPatch) -> Mock:
    sleep = Mock()
    monkeypatch.setattr(research.time, "sleep", sleep)
    return sleep


def test_start_research(mock_client: Mock) -> None:
    mock_create = mock_client.with_options.return_value.responses.create
    mock_create.return_value.id = "resp_test_123"

    query = "Investigate educational resources for mathematics."

    response_id = research.start_research(query)

    assert response_id == "resp_test_123"

    mock_client.with_options.assert_called_once_with(
        max_retries=0,
        timeout=30.0,
    )

    mock_create.assert_called_once_with(
        model="test-research-model",
        input=query,
        tools=[{"type": "web_search"}],
        reasoning={"effort": "high"},
        background=True,
        store=True,
        max_output_tokens=research.MAX_RESEARCH_OUTPUT_TOKENS,
        max_tool_calls=research.MAX_RESEARCH_TOOL_CALLS,
    )


@pytest.mark.parametrize("query", ["", "   "])
def test_start_research_rejects_empty_query(query: str, mock_client: Mock) -> None:
    with pytest.raises(ValueError, match="Research query cannot be empty"):
        research.start_research(query)

    mock_client.with_options.assert_not_called()


def test_get_research(mock_client: Mock) -> None:
    mock_responses = mock_client.with_options.return_value.responses

    mock_response = Mock(
        id="resp_test_123",
        status="in_progress",
    )
    mock_responses.retrieve.return_value = mock_response

    response = research.get_research("resp_test_123")

    assert response is mock_response

    mock_client.with_options.assert_called_once_with(
        max_retries=0,
        timeout=10.0,
    )
    mock_responses.retrieve.assert_called_once_with("resp_test_123")
    mock_responses.create.assert_not_called()


def test_poll_research_until_completed(mock_get: Mock, mock_sleep: Mock) -> None:
    response_id = "resp_test_123"
    completed_response = Mock(
        id=response_id,
        status="completed",
    )

    mock_get.side_effect = [
        Mock(id=response_id, status="queued"),
        Mock(id=response_id, status="in_progress"),
        completed_response,
    ]

    result = research.poll_research(response_id)

    assert result is completed_response
    assert mock_get.call_count == 3

    assert [request.args[0] for request in mock_get.call_args_list] == [response_id] * 3

    assert mock_sleep.call_args_list == [
        call(research.POLL_INTERVAL_SECONDS),
        call(research.POLL_INTERVAL_SECONDS),
    ]


@pytest.mark.parametrize(
    "status",
    ["completed", "failed", "cancelled", "incomplete"],
)
def test_poll_research_terminal_status(
    status: str,
    mock_get: Mock,
    mock_sleep: Mock,
) -> None:
    response = Mock(
        id="resp_test_123",
        status=status,
    )
    mock_get.return_value = response

    result = research.poll_research("resp_test_123")

    assert result is response
    mock_get.assert_called_once()
    mock_sleep.assert_not_called()


def test_poll_research_max_attempts(
    monkeypatch: pytest.MonkeyPatch,
    mock_get: Mock,
    mock_sleep: Mock,
) -> None:
    mock_get.return_value = Mock(status="in_progress")

    monkeypatch.setattr(research, "MAX_POLL_ATTEMPTS", 3)

    result = research.poll_research("resp_test_123")

    assert result is None
    assert mock_get.call_count == 3
    assert mock_sleep.call_count == 2


def test_poll_research_time_limit(
    monkeypatch: pytest.MonkeyPatch,
    mock_get: Mock,
    mock_sleep: Mock,
) -> None:
    mock_get.return_value = Mock(status="in_progress")
    mock_monotonic = Mock(
        side_effect=[0.0, 0.0, 120.0],
    )

    monkeypatch.setattr(research.time, "monotonic", mock_monotonic)

    result = research.poll_research("resp_test_123")

    assert result is None
    mock_get.assert_called_once()
    mock_sleep.assert_not_called()


def test_poll_research_adjusts_http_timeout(
    monkeypatch: pytest.MonkeyPatch,
    mock_get: Mock,
) -> None:
    completed_response = Mock(status="completed")
    mock_get.return_value = completed_response
    mock_monotonic = Mock(
        side_effect=[0.0, 117.0],
    )

    monkeypatch.setattr(research.time, "monotonic", mock_monotonic)

    result = research.poll_research("resp_test_123")

    assert result is completed_response
    mock_get.assert_called_once_with(
        "resp_test_123",
        timeout=3.0,
    )


def test_poll_research_resumes_existing_task(
    monkeypatch: pytest.MonkeyPatch,
    mock_get: Mock,
) -> None:
    response_id = "resp_test_123"
    completed_response = Mock(status="completed")

    mock_get.side_effect = [
        Mock(status="in_progress"),
        completed_response,
    ]
    mock_start = Mock()

    monkeypatch.setattr(research, "MAX_POLL_ATTEMPTS", 1)
    monkeypatch.setattr(research, "start_research", mock_start)

    first_result = research.poll_research(response_id)
    second_result = research.poll_research(response_id)

    assert first_result is None
    assert second_result is completed_response

    assert [request.args[0] for request in mock_get.call_args_list] == [
        response_id,
        response_id,
    ]

    mock_start.assert_not_called()


def test_poll_research_recovers_from_http_timeout(
    mock_get: Mock,
    mock_sleep: Mock,
) -> None:
    completed_response = Mock(status="completed")
    timeout_error = APITimeoutError(
        request=httpx2.Request("GET", "https://example.com"),
    )

    mock_get.side_effect = [timeout_error, completed_response]

    result = research.poll_research("resp_test_123")

    assert result is completed_response
    assert mock_get.call_count == 2
    mock_sleep.assert_called_once()

    assert [request.args[0] for request in mock_get.call_args_list] == [
        "resp_test_123"
    ] * 2


def test_poll_research_repeated_http_timeouts(
    monkeypatch: pytest.MonkeyPatch,
    mock_get: Mock,
    mock_sleep: Mock,
) -> None:
    timeout_error = APITimeoutError(
        request=httpx2.Request("GET", "https://example.com"),
    )

    mock_get.side_effect = timeout_error

    monkeypatch.setattr(research, "MAX_POLL_ATTEMPTS", 3)

    result = research.poll_research("resp_test_123")

    assert result is None
    assert mock_get.call_count == 3
    assert mock_sleep.call_count == 2


def test_extract_research_sources() -> None:
    citation = Mock(
        type="url_citation",
        title="Educational resources",
        url="https://example.com/resources",
    )
    response = Mock(
        output=[
            Mock(type="reasoning"),
            Mock(type="web_search_call"),
            Mock(
                type="message",
                content=[
                    Mock(
                        type="output_text",
                        annotations=[citation],
                    ),
                ],
            ),
        ],
    )

    result = research.extract_research_sources(response)

    assert result == [
        {
            "title": "Educational resources",
            "url": "https://example.com/resources",
        },
    ]


def test_extract_research_sources_removes_duplicates() -> None:
    first_citation = Mock(
        type="url_citation",
        title="First resource",
        url="https://example.com/first",
    )
    second_citation = Mock(
        type="url_citation",
        title="Second resource",
        url="https://example.com/second",
    )
    response = Mock(
        output=[
            Mock(
                type="message",
                content=[
                    Mock(
                        type="output_text",
                        annotations=[first_citation, second_citation],
                    ),
                    Mock(
                        type="output_text",
                        annotations=[first_citation],
                    ),
                ],
            ),
        ],
    )

    result = research.extract_research_sources(response)

    assert result == [
        {
            "title": "First resource",
            "url": "https://example.com/first",
        },
        {
            "title": "Second resource",
            "url": "https://example.com/second",
        },
    ]


def test_extract_research_sources_without_citations() -> None:
    response = Mock(
        output=[
            Mock(type="reasoning"),
            Mock(
                type="message",
                content=[
                    Mock(type="refusal"),
                    Mock(
                        type="output_text",
                        annotations=[],
                    ),
                ],
            ),
        ],
    )

    assert research.extract_research_sources(response) == []
