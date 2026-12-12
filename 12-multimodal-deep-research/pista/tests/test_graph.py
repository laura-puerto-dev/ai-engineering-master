import json
from unittest.mock import Mock

import graph as graph_module
import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from openai import OpenAIError
from prompts import SYSTEM_PROMPT


@pytest.fixture
def mock_model(monkeypatch: pytest.MonkeyPatch) -> Mock:
    model = Mock()
    monkeypatch.setattr(graph_module, "chat_model_with_tools", model)
    return model


@pytest.fixture
def mock_start(monkeypatch: pytest.MonkeyPatch) -> Mock:
    start = Mock()
    monkeypatch.setattr(graph_module, "start_research", start)
    return start


@pytest.fixture
def mock_poll(monkeypatch: pytest.MonkeyPatch) -> Mock:
    poll = Mock()
    monkeypatch.setattr(graph_module, "poll_research", poll)
    return poll


@pytest.fixture
def mock_sources(monkeypatch: pytest.MonkeyPatch) -> Mock:
    sources = Mock()
    monkeypatch.setattr(graph_module, "extract_research_sources", sources)
    return sources


def create_tool_call(name: str, args: dict, call_id: str) -> AIMessage:
    return AIMessage(
        content="",
        tool_calls=[{"name": name, "args": args, "id": call_id, "type": "tool_call"}],
    )


def research_tool_call(query: str, call_id: str = "call_research_123") -> AIMessage:
    return create_tool_call("request_deep_research", {"query": query}, call_id)


def test_chat_node_direct_response(mock_model: Mock) -> None:
    user_message = HumanMessage(content="¿Qué son las fracciones?")
    assistant_message = AIMessage(content="Una fracción representa una parte.")

    mock_model.invoke.return_value = assistant_message

    state: graph_module.PistaState = {"messages": [user_message]}
    result = graph_module.chat_node(state)

    assert result == {"messages": [assistant_message]}

    mock_model.invoke.assert_called_once()

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 2
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == SYSTEM_PROMPT
    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == user_message.content


def test_chat_node_preserves_conversation_history(mock_model: Mock) -> None:
    history = [
        HumanMessage(content="¿Qué es una fracción?"),
        AIMessage(content="Una parte de un todo."),
        HumanMessage(content="Dame un ejemplo."),
    ]

    assistant_message = AIMessage(content="Imagina media pizza.")

    mock_model.invoke.return_value = assistant_message

    state: graph_module.PistaState = {"messages": history}
    result = graph_module.chat_node(state)

    assert result == {"messages": [assistant_message]}

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 4
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == SYSTEM_PROMPT
    assert messages[1:] == history


@pytest.mark.parametrize(
    ("attachments", "expected_content"),
    [
        (
            {
                "image_path": "samples/fractions.png",
                "image_text": "Calculate 3/4 + 2/5.",
            },
            (
                "Help me explain this exercise."
                "\n\n[Content extracted from the attached image]\n"
                "Calculate 3/4 + 2/5."
            ),
        ),
        (
            {
                "audio_path": "samples/question.wav",
                "audio_text": "How can I explain fractions?",
            },
            (
                "Help me explain this exercise."
                "\n\n[Transcription of the attached audio]\n"
                "How can I explain fractions?"
            ),
        ),
        (
            {
                "image_path": "samples/fractions.png",
                "image_text": "Calculate 3/4 + 2/5.",
                "audio_path": "samples/question.wav",
                "audio_text": "How can I explain fractions?",
            },
            (
                "Help me explain this exercise."
                "\n\n[Content extracted from the attached image]\n"
                "Calculate 3/4 + 2/5."
                "\n\n[Transcription of the attached audio]\n"
                "How can I explain fractions?"
            ),
        ),
    ],
)
def test_chat_node_multimodal_content(
    mock_model: Mock,
    attachments: dict[str, str],
    expected_content: str,
) -> None:
    user_message = HumanMessage(
        content="Help me explain this exercise.",
        additional_kwargs=attachments.copy(),
    )

    assistant_message = AIMessage(content="Sample educational response.")

    mock_model.invoke.return_value = assistant_message

    state: graph_module.PistaState = {"messages": [user_message]}
    result = graph_module.chat_node(state)

    assert result == {"messages": [assistant_message]}

    mock_model.invoke.assert_called_once()

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 2
    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == expected_content
    assert messages[1].additional_kwargs == {}

    assert user_message.content == "Help me explain this exercise."
    assert user_message.additional_kwargs == attachments


@pytest.fixture
def test_workflow():
    return graph_module.builder.compile(checkpointer=InMemorySaver())


def test_conversation_memory(
    mock_model: Mock,
    test_workflow,
) -> None:
    mock_model.invoke.side_effect = [
        AIMessage(content="A fraction represents part of a whole."),
        AIMessage(content="Imagine half a pizza."),
    ]

    config: RunnableConfig = {"configurable": {"thread_id": "test-memory"}}

    first_message = HumanMessage(content="What is a fraction?")
    second_message = HumanMessage(content="Give me an example.")

    test_workflow.invoke(
        {"messages": [first_message]},
        config=config,
    )

    result = test_workflow.invoke(
        {"messages": [second_message]},
        config=config,
    )

    assert len(result["messages"]) == 4
    assert result["messages"][-1].content == "Imagine half a pizza."

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 4
    assert messages[1].content == first_message.content
    assert messages[2].content == "A fraction represents part of a whole."
    assert messages[3].content == second_message.content


def test_conversation_thread_isolation(
    mock_model: Mock,
    test_workflow,
) -> None:
    mock_model.invoke.side_effect = [
        AIMessage(content="Fractions explanation."),
        AIMessage(content="Density explanation."),
    ]

    first_config: RunnableConfig = {"configurable": {"thread_id": "test-thread-1"}}
    second_config: RunnableConfig = {"configurable": {"thread_id": "test-thread-2"}}

    test_workflow.invoke(
        {"messages": [HumanMessage(content="Explain fractions.")]},
        config=first_config,
    )

    test_workflow.invoke(
        {"messages": [HumanMessage(content="Explain density.")]},
        config=second_config,
    )

    first_state = test_workflow.get_state(first_config)
    second_state = test_workflow.get_state(second_config)

    first_messages = first_state.values["messages"]
    second_messages = second_state.values["messages"]

    assert len(first_messages) == 2
    assert len(second_messages) == 2

    assert first_messages[0].content == "Explain fractions."
    assert first_messages[1].content == "Fractions explanation."

    assert second_messages[0].content == "Explain density."
    assert second_messages[1].content == "Density explanation."

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 2
    assert messages[1].content == "Explain density."


def test_multimodal_content_persistence(
    mock_model: Mock,
    test_workflow,
) -> None:
    mock_model.invoke.side_effect = [
        AIMessage(content="Initial explanation."),
        AIMessage(content="Additional hint."),
    ]

    config: RunnableConfig = {"configurable": {"thread_id": "test-multimodal-memory"}}

    attachments = {
        "image_path": "samples/fractions.png",
        "image_text": "Calculate 3/4 + 2/5.",
        "audio_path": "samples/question.wav",
        "audio_text": "How can I explain fractions?",
    }

    first_message = HumanMessage(
        content="Help me explain this exercise.",
        additional_kwargs=attachments.copy(),
    )

    test_workflow.invoke(
        {"messages": [first_message]},
        config=config,
    )

    test_workflow.invoke(
        {"messages": [HumanMessage(content="Give me another hint.")]},
        config=config,
    )

    state = test_workflow.get_state(config)
    stored_messages = state.values["messages"]

    assert len(stored_messages) == 4
    assert stored_messages[0].content == first_message.content
    assert stored_messages[0].additional_kwargs == attachments

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 4
    assert messages[1].content == (
        "Help me explain this exercise."
        "\n\n[Content extracted from the attached image]\n"
        "Calculate 3/4 + 2/5."
        "\n\n[Transcription of the attached audio]\n"
        "How can I explain fractions?"
    )
    assert messages[1].additional_kwargs == {}
    assert messages[3].content == "Give me another hint."


def test_get_last_assistant_response(
    mock_model: Mock,
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
) -> None:
    mock_model.invoke.side_effect = [
        AIMessage(content="First explanation."),
        AIMessage(content="Latest explanation."),
        AIMessage(content="Another thread explanation."),
    ]

    monkeypatch.setattr(graph_module, "graph", test_workflow)

    first_config: RunnableConfig = {"configurable": {"thread_id": "test-response-1"}}
    second_config: RunnableConfig = {"configurable": {"thread_id": "test-response-2"}}

    test_workflow.invoke(
        {"messages": [HumanMessage(content="Explain fractions.")]},
        config=first_config,
    )

    test_workflow.invoke(
        {"messages": [HumanMessage(content="Give me an example.")]},
        config=first_config,
    )

    test_workflow.invoke(
        {"messages": [HumanMessage(content="Explain density.")]},
        config=second_config,
    )

    assert (
        graph_module.get_last_assistant_response("test-response-1")
        == "Latest explanation."
    )

    assert (
        graph_module.get_last_assistant_response("test-response-2")
        == "Another thread explanation."
    )


def test_get_last_assistant_response_empty_thread(
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
) -> None:
    monkeypatch.setattr(graph_module, "graph", test_workflow)

    assert graph_module.get_last_assistant_response("empty-thread") is None


def test_workflow_direct_response(
    mock_model: Mock,
    test_workflow,
) -> None:
    mock_model.invoke.return_value = AIMessage(
        content="A fraction represents part of a whole."
    )

    config: RunnableConfig = {"configurable": {"thread_id": "test-direct"}}

    result = test_workflow.invoke(
        {"messages": [HumanMessage(content="What is a fraction?")]},
        config=config,
    )

    assert len(result["messages"]) == 2
    assert isinstance(result["messages"][-1], AIMessage)
    assert not any(isinstance(message, ToolMessage) for message in result["messages"])

    mock_model.invoke.assert_called_once()


@pytest.mark.parametrize(
    ("topic", "expected_count"),
    [
        ("fractions", 2),
        ("logarithms", 0),
    ],
)
def test_workflow_tool_call(
    mock_model: Mock,
    test_workflow,
    topic: str,
    expected_count: int,
) -> None:
    mock_model.invoke.side_effect = [
        create_tool_call(
            "find_educational_resource",
            {"subject": "mathematics", "topic": topic},
            "test-tool-call",
        ),
        AIMessage(content="Educational resource response."),
    ]

    config: RunnableConfig = {"configurable": {"thread_id": "test-tool"}}

    result = test_workflow.invoke(
        {"messages": [HumanMessage(content=f"Find resources about {topic}.")]},
        config=config,
    )

    messages = result["messages"]

    assert len(messages) == 4
    assert isinstance(messages[1], AIMessage)
    assert isinstance(messages[2], ToolMessage)
    assert messages[2].name == "find_educational_resource"
    assert messages[2].tool_call_id == "test-tool-call"

    content = messages[2].content

    resources = json.loads(content) if isinstance(content, str) else content

    assert isinstance(resources, list)
    assert len(resources) == expected_count
    assert messages[3].content == "Educational resource response."
    assert mock_model.invoke.call_count == 2

    model_messages = mock_model.invoke.call_args.args[0]

    assert isinstance(model_messages[-1], ToolMessage)
    assert model_messages[-1].content == messages[2].content


def test_workflow_tool_validation_error(
    mock_model: Mock,
    test_workflow,
) -> None:
    mock_model.invoke.side_effect = [
        create_tool_call(
            "find_educational_resource",
            {"subject": "history", "topic": "fractions"},
            "test-invalid-tool-call",
        ),
        AIMessage(content="The requested subject is not supported."),
    ]

    config: RunnableConfig = {"configurable": {"thread_id": "test-tool-error"}}

    result = test_workflow.invoke(
        {"messages": [HumanMessage(content="Find history resources.")]},
        config=config,
    )

    messages = result["messages"]

    assert len(messages) == 4
    assert isinstance(messages[2], ToolMessage)
    assert messages[2].status == "error"
    assert messages[2].tool_call_id == "test-invalid-tool-call"
    assert "Unsupported subject" in messages[2].text
    assert messages[3].content == "The requested subject is not supported."
    assert mock_model.invoke.call_count == 2


def test_workflow_research_completed(
    mock_model: Mock,
    mock_start: Mock,
    mock_poll: Mock,
    mock_sources: Mock,
    test_workflow,
) -> None:
    query = "Investigate educational resources for mathematics."
    response_id = "resp_research_123"
    report = "Informe de recursos educativos para Matemáticas."
    sources = [
        {
            "title": "Educational resources",
            "url": "https://example.com/resources",
        },
    ]

    mock_model.invoke.return_value = research_tool_call(query)

    mock_start.return_value = response_id
    mock_poll.return_value = Mock(status="completed", output_text=report)
    mock_sources.return_value = sources

    config: RunnableConfig = {"configurable": {"thread_id": "research-test"}}

    result = test_workflow.invoke(
        {"messages": [HumanMessage(content=query)]},
        config=config,
    )

    assert result["research_id"] == response_id
    assert result["research_query"] == query
    assert result["research_status"] == "completed"
    assert result["research_result"] == report
    assert result["research_sources"] == sources

    assert isinstance(result["messages"][-2], ToolMessage)
    assert result["messages"][-2].tool_call_id == "call_research_123"
    assert result["messages"][-1].text == report

    mock_model.invoke.assert_called_once()
    mock_start.assert_called_once_with(query)
    mock_poll.assert_called_once_with(response_id)
    mock_sources.assert_called_once_with(mock_poll.return_value)

    saved_state = test_workflow.get_state(config).values

    assert saved_state["research_id"] == response_id
    assert saved_state["research_status"] == "completed"
    assert saved_state["research_result"] == report
    assert saved_state["research_sources"] == sources


def test_workflow_research_checkpoint_before_polling(
    mock_model: Mock,
    mock_start: Mock,
    mock_poll: Mock,
    test_workflow,
) -> None:
    query = "Investigate educational resources."
    response_id = "resp_research_123"

    config: RunnableConfig = {"configurable": {"thread_id": "research-checkpoint"}}

    mock_model.invoke.return_value = research_tool_call(query)

    mock_start.return_value = response_id

    def check_checkpoint(current_response_id: str) -> None:
        saved_state = test_workflow.get_state(config).values

        assert current_response_id == response_id
        assert saved_state["research_id"] == response_id
        assert saved_state["research_query"] == query
        assert saved_state["research_status"] == "pending"

    mock_poll.side_effect = check_checkpoint

    result = test_workflow.invoke(
        {"messages": [HumanMessage(content=query)]},
        config=config,
        durability="sync",
    )

    assert result["research_id"] == response_id
    assert result["research_status"] == "pending"
    assert "/research-status" in result["messages"][-1].text

    mock_start.assert_called_once_with(query)
    mock_poll.assert_called_once_with(response_id)
    mock_model.invoke.assert_called_once()


def test_workflow_research_prevents_duplicate_start(
    mock_model: Mock,
    mock_start: Mock,
    mock_poll: Mock,
    test_workflow,
) -> None:
    query = "Investigate educational resources."
    response_id = "resp_research_123"

    config: RunnableConfig = {"configurable": {"thread_id": "research-duplicate"}}

    mock_model.invoke.side_effect = [
        research_tool_call(query, f"call_research_{index}") for index in range(2)
    ]

    mock_start.return_value = response_id
    mock_poll.return_value = None

    first_result = test_workflow.invoke(
        {"messages": [HumanMessage(content=query)]},
        config=config,
        durability="sync",
    )

    assert first_result["research_status"] == "pending"

    second_result = test_workflow.invoke(
        {"messages": [HumanMessage(content="Start another research task.")]},
        config=config,
        durability="sync",
    )

    assert second_result["research_id"] == response_id
    assert second_result["research_query"] == query
    assert second_result["research_status"] == "pending"

    tool_message = second_result["messages"][-2]

    assert isinstance(tool_message, ToolMessage)
    assert tool_message.status == "error"
    assert "/research-status" in second_result["messages"][-1].text

    mock_start.assert_called_once_with(query)
    mock_poll.assert_called_once_with(response_id)
    assert mock_model.invoke.call_count == 2


def test_workflow_research_start_error(
    mock_model: Mock,
    mock_start: Mock,
    mock_poll: Mock,
    test_workflow,
) -> None:
    query = "Investigate educational resources."

    config: RunnableConfig = {"configurable": {"thread_id": "research-start-error"}}

    mock_model.invoke.return_value = research_tool_call(query)

    mock_start.side_effect = OpenAIError("Research service unavailable.")

    result = test_workflow.invoke(
        {"messages": [HumanMessage(content=query)]},
        config=config,
        durability="sync",
    )

    assert "research_id" not in result
    assert "research_status" not in result

    tool_message = result["messages"][-2]

    assert isinstance(tool_message, ToolMessage)
    assert tool_message.status == "error"
    assert tool_message.tool_call_id == "call_research_123"
    assert "Research service unavailable" in tool_message.text

    assert isinstance(result["messages"][-1], AIMessage)
    assert "No he podido iniciar" in result["messages"][-1].text

    mock_start.assert_called_once_with(query)
    mock_poll.assert_not_called()
    mock_model.invoke.assert_called_once()


def test_workflow_research_poll_error(
    mock_model: Mock,
    mock_start: Mock,
    mock_poll: Mock,
    test_workflow,
) -> None:
    query = "Investigate educational resources."
    response_id = "resp_research_123"

    config: RunnableConfig = {"configurable": {"thread_id": "research-poll-error"}}

    mock_model.invoke.return_value = research_tool_call(query)

    mock_start.return_value = response_id
    mock_poll.side_effect = OpenAIError("Research service unavailable.")

    result = test_workflow.invoke(
        {"messages": [HumanMessage(content=query)]},
        config=config,
        durability="sync",
    )

    assert result["research_id"] == response_id
    assert result["research_query"] == query
    assert result["research_status"] == "pending"
    assert result["research_result"] == ""
    assert result["research_sources"] == []

    assert isinstance(result["messages"][-1], AIMessage)
    assert "No he podido consultar" in result["messages"][-1].text
    assert "/research-status" in result["messages"][-1].text

    mock_start.assert_called_once_with(query)
    mock_poll.assert_called_once_with(response_id)
    mock_model.invoke.assert_called_once()

    saved_state = test_workflow.get_state(config).values

    assert saved_state["research_id"] == response_id
    assert saved_state["research_status"] == "pending"


@pytest.mark.parametrize(
    "status",
    ["failed", "cancelled", "incomplete"],
)
def test_workflow_research_unsuccessful_status(
    mock_model: Mock,
    mock_start: Mock,
    mock_poll: Mock,
    mock_sources: Mock,
    test_workflow,
    status: str,
) -> None:
    query = "Investigate educational resources."
    response_id = "resp_research_123"

    config: RunnableConfig = {"configurable": {"thread_id": "research-terminal-status"}}

    mock_model.invoke.return_value = research_tool_call(query)

    mock_start.return_value = response_id
    mock_poll.return_value = Mock(status=status)

    result = test_workflow.invoke(
        {"messages": [HumanMessage(content=query)]},
        config=config,
        durability="sync",
    )

    assert result["research_id"] == response_id
    assert result["research_status"] == status
    assert result["research_result"] == ""
    assert result["research_sources"] == []

    assert isinstance(result["messages"][-1], AIMessage)
    assert status in result["messages"][-1].text

    mock_start.assert_called_once_with(query)
    mock_poll.assert_called_once_with(response_id)
    mock_sources.assert_not_called()
    mock_model.invoke.assert_called_once()


def test_workflow_research_thread_isolation(
    mock_model: Mock,
    mock_start: Mock,
    mock_poll: Mock,
    test_workflow,
) -> None:
    first_query = "Investigate mathematics resources."
    second_query = "Investigate physics resources."

    first_config: RunnableConfig = {"configurable": {"thread_id": "research-thread-1"}}
    second_config: RunnableConfig = {"configurable": {"thread_id": "research-thread-2"}}

    mock_model.invoke.side_effect = [
        research_tool_call(query, f"call_research_{index}")
        for index, query in enumerate([first_query, second_query])
    ]

    mock_start.side_effect = ["resp_research_1", "resp_research_2"]
    mock_poll.return_value = None

    test_workflow.invoke(
        {"messages": [HumanMessage(content=first_query)]},
        config=first_config,
        durability="sync",
    )

    test_workflow.invoke(
        {"messages": [HumanMessage(content=second_query)]},
        config=second_config,
        durability="sync",
    )

    first_state = test_workflow.get_state(first_config).values
    second_state = test_workflow.get_state(second_config).values

    assert first_state["research_id"] == "resp_research_1"
    assert first_state["research_query"] == first_query
    assert first_state["research_status"] == "pending"

    assert second_state["research_id"] == "resp_research_2"
    assert second_state["research_query"] == second_query
    assert second_state["research_status"] == "pending"

    assert mock_start.call_count == 2

    assert [request.args[0] for request in mock_poll.call_args_list] == [
        "resp_research_1",
        "resp_research_2",
    ]


def test_workflow_research_resume(
    mock_model: Mock,
    mock_start: Mock,
    mock_poll: Mock,
    mock_sources: Mock,
    test_workflow,
) -> None:
    query = "Investigate educational resources."
    response_id = "resp_research_123"
    report = "Informe de recursos educativos."
    sources = [
        {
            "title": "Educational resources",
            "url": "https://example.com/resources",
        },
    ]

    config: RunnableConfig = {"configurable": {"thread_id": "research-resume"}}

    mock_model.invoke.side_effect = [
        research_tool_call(query),
        AIMessage(content="Podemos utilizar estos recursos."),
    ]

    mock_start.return_value = response_id
    mock_poll.side_effect = [None, Mock(status="completed", output_text=report)]
    mock_sources.return_value = sources

    initial_result = test_workflow.invoke(
        {
            "messages": [HumanMessage(content=query)],
            "resume_research": False,
        },
        config=config,
        durability="sync",
    )

    assert initial_result["research_status"] == "pending"

    resumed_result = test_workflow.invoke(
        {
            "messages": [],
            "resume_research": True,
        },
        config=config,
        durability="sync",
    )

    assert resumed_result["research_id"] == response_id
    assert resumed_result["research_status"] == "completed"
    assert resumed_result["research_result"] == report
    assert resumed_result["research_sources"] == sources
    assert resumed_result["messages"][-1].text == report

    mock_start.assert_called_once_with(query)
    mock_model.invoke.assert_called_once()

    assert [request.args[0] for request in mock_poll.call_args_list] == [
        response_id,
        response_id,
    ]

    final_result = test_workflow.invoke(
        {
            "messages": [
                HumanMessage(content="¿Cómo utilizo estos recursos?"),
            ],
            "resume_research": False,
        },
        config=config,
        durability="sync",
    )

    assert final_result["messages"][-1].text == ("Podemos utilizar estos recursos.")
    assert final_result["research_status"] == "completed"
    assert final_result["research_result"] == report

    assert mock_model.invoke.call_count == 2
    assert mock_poll.call_count == 2
    mock_start.assert_called_once_with(query)

    model_messages = mock_model.invoke.call_args.args[0]

    assert any(
        isinstance(message, AIMessage) and message.text == report
        for message in model_messages
    )
