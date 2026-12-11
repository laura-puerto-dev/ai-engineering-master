import json
from unittest.mock import Mock

import graph as graph_module
import pytest
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_core.runnables import RunnableConfig
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import MessagesState
from prompts import SYSTEM_PROMPT


def test_chat_node_direct_response(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    user_message = HumanMessage(content="¿Qué son las fracciones?")
    assistant_message = AIMessage(content="Una fracción representa una parte.")

    mock_model = Mock()
    mock_model.invoke.return_value = assistant_message

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

    state: MessagesState = {"messages": [user_message]}
    result = graph_module.chat_node(state)

    assert result == {"messages": [assistant_message]}

    mock_model.invoke.assert_called_once()

    messages = mock_model.invoke.call_args.args[0]

    assert len(messages) == 2
    assert isinstance(messages[0], SystemMessage)
    assert messages[0].content == SYSTEM_PROMPT
    assert isinstance(messages[1], HumanMessage)
    assert messages[1].content == user_message.content


def test_chat_node_preserves_conversation_history(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    history = [
        HumanMessage(content="¿Qué es una fracción?"),
        AIMessage(content="Una parte de un todo."),
        HumanMessage(content="Dame un ejemplo."),
    ]

    assistant_message = AIMessage(content="Imagina media pizza.")

    mock_model = Mock()
    mock_model.invoke.return_value = assistant_message

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

    state: MessagesState = {"messages": history}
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
    monkeypatch: pytest.MonkeyPatch,
    attachments: dict[str, str],
    expected_content: str,
) -> None:
    user_message = HumanMessage(
        content="Help me explain this exercise.",
        additional_kwargs=attachments.copy(),
    )

    assistant_message = AIMessage(content="Sample educational response.")

    mock_model = Mock()
    mock_model.invoke.return_value = assistant_message

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

    state: MessagesState = {"messages": [user_message]}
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
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
) -> None:
    mock_model = Mock()
    mock_model.invoke.side_effect = [
        AIMessage(content="A fraction represents part of a whole."),
        AIMessage(content="Imagine half a pizza."),
    ]

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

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
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
) -> None:
    mock_model = Mock()
    mock_model.invoke.side_effect = [
        AIMessage(content="Fractions explanation."),
        AIMessage(content="Density explanation."),
    ]

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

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
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
) -> None:
    mock_model = Mock()
    mock_model.invoke.side_effect = [
        AIMessage(content="Initial explanation."),
        AIMessage(content="Additional hint."),
    ]

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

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
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
) -> None:
    mock_model = Mock()
    mock_model.invoke.side_effect = [
        AIMessage(content="First explanation."),
        AIMessage(content="Latest explanation."),
        AIMessage(content="Another thread explanation."),
    ]

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)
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
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
) -> None:
    mock_model = Mock()
    mock_model.invoke.return_value = AIMessage(
        content="A fraction represents part of a whole."
    )

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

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
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
    topic: str,
    expected_count: int,
) -> None:
    mock_model = Mock()
    mock_model.invoke.side_effect = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "find_educational_resource",
                    "args": {
                        "subject": "mathematics",
                        "topic": topic,
                    },
                    "id": "test-tool-call",
                }
            ],
        ),
        AIMessage(content="Educational resource response."),
    ]

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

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
    monkeypatch: pytest.MonkeyPatch,
    test_workflow,
) -> None:
    mock_model = Mock()
    mock_model.invoke.side_effect = [
        AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "find_educational_resource",
                    "args": {
                        "subject": "history",
                        "topic": "fractions",
                    },
                    "id": "test-invalid-tool-call",
                }
            ],
        ),
        AIMessage(content="The requested subject is not supported."),
    ]

    monkeypatch.setattr(graph_module, "chat_model_with_tools", mock_model)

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
