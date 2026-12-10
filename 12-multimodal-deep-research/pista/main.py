from pathlib import Path

from graph import graph
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from multimodal import extract_image_text, transcribe_audio, validate_audio


def main() -> None:
    thread_id = "pista-001"
    pending_image: Path | None = None
    pending_audio: Path | None = None

    print("¡Hola! Soy Pista. Escribe 'exit' para salir.")
    print("Usa '/thread <id>' para cambiar de conversación.")
    print("Usa '/image <path>' para adjuntar una imagen.")
    print("Usa '/audio <path>' para adjuntar un audio.")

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

        result = graph.invoke(
            {"messages": [message]},
            config=config,
        )

        pending_image = None
        pending_audio = None

        assistant_response = result["messages"][-1].text

        print(f"\nPista: {assistant_response}")


if __name__ == "__main__":
    main()
