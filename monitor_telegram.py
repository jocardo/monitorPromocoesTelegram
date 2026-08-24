import asyncio
import os
import re
import unicodedata
from collections.abc import Iterable

from dotenv import load_dotenv
from telethon import TelegramClient, events
from telethon.tl.custom.dialog import Dialog


load_dotenv()


def required_env(name: str) -> str:
    value = os.getenv(name, "").strip()
    if not value:
        raise RuntimeError(f"Defina {name} no arquivo .env")
    return value


def normalize(value: str) -> str:
    without_accents = "".join(
        char
        for char in unicodedata.normalize("NFKD", value)
        if not unicodedata.combining(char)
    )
    return re.sub(r"\s+", " ", without_accents.casefold()).strip()


def configured_channels() -> list[str]:
    channels = [item.strip() for item in os.getenv("CANAIS", "").split(",")]
    channels = [item for item in channels if item]
    if not channels:
        raise RuntimeError("Defina pelo menos um canal em CANAIS no arquivo .env")
    return channels


API_ID = int(required_env("API_ID"))
API_HASH = required_env("API_HASH")
SESSION = os.getenv("SESSION", "monitor_telegram")
ALERT_CHAT = os.getenv("ALERT_CHAT", "me")
KEYWORDS = [
    normalize(item)
    for item in os.getenv("PALAVRAS_CHAVE", "filtro de linha").split(",")
    if item.strip()
]
CHANNELS = configured_channels()


def message_matches(text: str | None) -> bool:
    normalized_text = normalize(text or "")
    return any(keyword in normalized_text for keyword in KEYWORDS)


def extract_price(text: str | None) -> str | None:
    match = re.search(
        r"R\$\s*(\d{1,3}(?:\.\d{3})*|\d+),\d{2}",
        text or "",
        flags=re.IGNORECASE,
    )
    return match.group(0) if match else None


def message_link(message: object, entity: object) -> str:
    link = getattr(message, "link", None)
    if link:
        return link
    username = getattr(entity, "username", None)
    message_id = getattr(message, "id", "")
    if username:
        return f"https://t.me/{username}/{message_id}"
    return "link indisponível"


async def alert(client: TelegramClient, message: object, entity: object) -> None:
    channel_name = getattr(entity, "title", None) or getattr(entity, "username", None)
    text = getattr(message, "message", "").strip()
    price = extract_price(text) or "não encontrado"
    await client.send_message(
        ALERT_CHAT,
        "Encontrado no Telegram\n"
        f"Canal: {channel_name or 'desconhecido'}\n"
        f"Preço encontrado: {price}\n"
        f"Mensagem: {text[:1000]}\n"
        f"Link: {message_link(message, entity)}",
    )
    print(f"Alerta enviado: {channel_name} - {text[:80]}")


async def scan_unread(client: TelegramClient, entities: Iterable[object]) -> None:
    entity_ids = {getattr(entity, "id", None) for entity in entities}
    async for dialog in client.iter_dialogs():
        if not isinstance(dialog, Dialog) or dialog.entity.id not in entity_ids:
            continue
        if dialog.unread_count <= 0:
            continue
        print(f"Verificando {dialog.name}: {dialog.unread_count} mensagem(ns) não lida(s)")
        async for message in client.iter_messages(
            dialog.entity, limit=dialog.unread_count
        ):
            if message_matches(message.message):
                await alert(client, message, dialog.entity)


async def main() -> None:
    client = TelegramClient(SESSION, API_ID, API_HASH)
    await client.start()
    entities = [await client.get_entity(channel) for channel in CHANNELS]

    @client.on(events.NewMessage(chats=entities))
    async def handle_new_message(event: events.NewMessage.Event) -> None:
        if message_matches(event.message.message):
            await alert(client, event.message, event.chat)

    print("Monitorando: " + ", ".join(CHANNELS))
    await scan_unread(client, entities)
    print("Aguardando novas mensagens. Pressione Ctrl+C para sair.")
    await client.run_until_disconnected()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Monitor encerrado.")