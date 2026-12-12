from pathlib import Path

from graph import get_last_assistant_response, graph
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from multimodal import (
    extract_image_text,
    generate_audio,
    prepare_audio_text,
    transcribe_audio,
    validate_audio,
)
from openai import OpenAIError
from research import save_research_result
from websockets.exceptions import WebSocketException


def handle_tts(thread_id: str) -> None:
    last_response = get_last_assistant_response(thread_id)

    if not last_response:
        print("No hay ninguna respuesta para convertir en audio.")
        return

    print("Generando audio...")

    try:
        audio_text = prepare_audio_text(last_response)

        output_path = Path("outputs/response.wav")
        output_path.parent.mkdir(parents=True, exist_ok=True)

        generate_audio(audio_text, output_path)

    except (
        OpenAIError,
        WebSocketException,
        OSError,
        ValueError,
        RuntimeError,
    ) as exc:
        print(f"Error al generar el audio: {exc}")
        return

    print(f"\nPista (audio): {audio_text}")
    print(f"Audio generado: {output_path}")


def handle_research_status(thread_id: str) -> None:
    config: RunnableConfig = {
        "configurable": {"thread_id": thread_id},
    }

    state = graph.get_state(config).values
    research_status = state.get("research_status")

    if research_status is None:
        print("No hay ninguna investigación en este hilo.")
        return

    if research_status == "completed":
        print(f"\nPista: {state['research_result']}")
        return

    if research_status != "pending":
        print(f"Estado de la investigación: {research_status}.")
        return

    print("Consultando la investigación pendiente...")

    result = graph.invoke(
        {
            "messages": [],
            "resume_research": True,
        },
        config=config,
        durability="sync",
    )

    print(f"\nPista: {result['messages'][-1].text}")

    if result.get("research_status") == "completed":
        persist_research_result(thread_id)


def process_message(
    user_input: str,
    thread_id: str,
    pending_image: Path | None,
    pending_audio: Path | None,
) -> str:
    config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

    additional_kwargs: dict[str, str] = {}
    if pending_image is not None:
        additional_kwargs["image_path"] = str(pending_image)
        additional_kwargs["image_text"] = extract_image_text(pending_image)

    if pending_audio is not None:
        additional_kwargs["audio_path"] = str(pending_audio)
        additional_kwargs["audio_text"] = transcribe_audio(pending_audio)

    message = HumanMessage(
        content=user_input,
        additional_kwargs=additional_kwargs,
    )

    previous_research_id = graph.get_state(config).values.get("research_id")

    result = graph.invoke(
        {
            "messages": [message],
            "resume_research": False,
        },
        config=config,
        durability="sync",
    )

    if (
        result.get("research_status") == "completed"
        and result.get("research_id") != previous_research_id
    ):
        persist_research_result(thread_id)

    return result["messages"][-1].text


def persist_research_result(thread_id: str) -> None:
    """Persist the completed research result for the current thread."""
    config: RunnableConfig = {
        "configurable": {"thread_id": thread_id},
    }
    state = graph.get_state(config).values

    if state.get("research_status") != "completed":
        return

    try:
        save_research_result(
            response_id=state["research_id"],
            query=state["research_query"],
            result=state["research_result"],
            sources=state["research_sources"],
        )
    except OSError as exc:
        print(f"Error al guardar la investigación: {exc}")
        return

    print("Investigación guardada: outputs/research.json")


def main() -> None:
    thread_id = "pista-001"
    pending_image: Path | None = None
    pending_audio: Path | None = None

    print("¡Hola! Soy Pista. Escribe 'exit' para salir.")
    print("Usa '/thread <id>' para cambiar de conversación.")
    print("Usa '/image <path>' para adjuntar una imagen.")
    print("Usa '/audio <path>' para adjuntar un audio.")
    print("Usa '/tts' para generar un audio de la última respuesta.")
    print("/research-status: consultar la investigación del hilo actual.")

    while True:
        user_input = input(f"\n[{thread_id}] Tú: ").strip()

        if user_input.lower() == "exit":
            break

        if not user_input:
            continue

        if user_input == "/thread" or user_input.startswith("/thread "):
            new_thread_id = user_input[len("/thread") :].strip()

            if not new_thread_id:
                print("Uso: /thread <id>")
                continue

            thread_id = new_thread_id
            print(f"Conversación activa: {thread_id}")

            pending_image = None
            pending_audio = None
            continue

        if user_input == "/image" or user_input.startswith("/image "):
            image_path = Path(user_input[len("/image") :].strip())

            if not image_path.is_file():
                print("Error: el archivo no existe o no es válido.")
                continue

            pending_image = image_path
            print(f"Imagen adjuntada: {pending_image.name}")
            continue

        if user_input == "/audio" or user_input.startswith("/audio "):
            audio_path = Path(user_input[len("/audio") :].strip())

            try:
                validate_audio(audio_path)
            except ValueError as exc:
                print(f"Error: {exc}")
                continue

            pending_audio = audio_path
            print(f"Audio adjuntado: {pending_audio.name}")
            continue

        if user_input == "/tts":
            handle_tts(thread_id)
            continue

        if user_input == "/research-status":
            handle_research_status(thread_id)
            continue

        assistant_response = process_message(
            user_input,
            thread_id,
            pending_image,
            pending_audio,
        )

        pending_image = None
        pending_audio = None

        print(f"\nPista: {assistant_response}")


if __name__ == "__main__":
    main()
