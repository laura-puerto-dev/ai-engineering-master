from pathlib import Path

from graph import graph
from langchain_core.messages import HumanMessage
from langchain_core.runnables import RunnableConfig
from multimodal import extract_image_text


def main() -> None:
    thread_id = "pista-001"
    pending_image: Path | None = None

    print("¡Hola! Soy Pista. Escribe 'exit' para salir.")
    print("Usa '/thread <id>' para cambiar de conversación.")
    print("Usa '/image <path>' para adjuntar una imagen.")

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
            continue

        if user_input == "/image" or user_input.startswith("/image "):
            image_path = Path(user_input[len("/image") :].strip())

            if not image_path.is_file():
                print("Error: el archivo no existe o no es válido.")
                continue

            pending_image = image_path
            print(f"Imagen adjuntada: {pending_image.name}")
            continue

        config: RunnableConfig = {"configurable": {"thread_id": thread_id}}

        if pending_image is not None:
            image_text = extract_image_text(pending_image)

            message = HumanMessage(
                content=user_input,
                additional_kwargs={
                    "image_path": str(pending_image),
                    "image_text": image_text,
                },
            )
        else:
            message = HumanMessage(content=user_input)

        result = graph.invoke(
            {"messages": [message]},
            config=config,
        )

        pending_image = None

        assistant_response = result["messages"][-1].text

        print(f"\nPista: {assistant_response}")


if __name__ == "__main__":
    main()
