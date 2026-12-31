import asyncio
import html
import logging
import os
from pathlib import Path

import spotipy
from spotipy.oauth2 import SpotifyClientCredentials
from aiogram import Bot
from aiogram.enums import ParseMode

BOT_TOKEN = os.environ["BOT_TOKEN"]
SPOTIFY_CLIENT_ID = os.environ["SPOTIFY_CLIENT_ID"]
SPOTIFY_CLIENT_SECRET = os.environ["SPOTIFY_CLIENT_SECRET"]
CHANNEL_ID = os.environ["CHANNEL_ID"]

ARTIST_ID = "4vspgFhPBaMODllKsXKEXi"
STATE_FILE = Path("last_release.txt")

logging.basicConfig(level=logging.INFO)

sp = spotipy.Spotify(
    auth_manager=SpotifyClientCredentials(
        client_id=SPOTIFY_CLIENT_ID,
        client_secret=SPOTIFY_CLIENT_SECRET,
    )
)


def get_latest_release():
    results = sp.artist_albums(
        ARTIST_ID,
        include_groups="album,single",
        limit=10,
    )
    items = results.get("items", [])
    if not items:
        return None
    items.sort(key=lambda x: x.get("release_date", ""), reverse=True)
    return items[0]


def get_artist_name() -> str:
    try:
        return sp.artist(ARTIST_ID)["name"]
    except Exception:
        return "Артист"


async def post_to_channel(artist_name: str, release: dict):
    bot = Bot(token=BOT_TOKEN)
    try:
        safe_artist = html.escape(artist_name)
        safe_name = html.escape(release["name"])
        release_type = html.escape(release.get("album_type", "release").capitalize())
        release_date = html.escape(release.get("release_date", "невідомо"))
        url = html.escape(release["external_urls"]["spotify"], quote=True)

        caption = (
            "🔥 <b>Да будет ДРОП братья и сестры!</b>\n\n"
            f"🎤 Артист: <b>{safe_artist}</b>\n"
            f"💿 {release_type}: <b>{safe_name}</b>\n"
            f"📅 Дата: {release_date}\n\n"
            f'🔗 <a href="{url}">Слухати у Spotify</a>'
        )

        images = release.get("images", [])
        if images:
            await bot.send_photo(
                chat_id=CHANNEL_ID,
                photo=images[0]["url"],
                caption=caption,
                parse_mode=ParseMode.HTML,
            )
        else:
            await bot.send_message(
                chat_id=CHANNEL_ID,
                text=caption,
                parse_mode=ParseMode.HTML,
            )
    finally:
        await bot.session.close()


async def main():
    latest = get_latest_release()
    if not latest:
        logging.info("Релізів не знайдено.")
        return

    current_id = latest["id"]
    last_id = STATE_FILE.read_text(encoding="utf-8").strip() if STATE_FILE.exists() else None

    if not last_id:
        STATE_FILE.write_text(current_id, encoding="utf-8")
        logging.info(f"Запам'ятовано поточний реліз: {latest['name']} ({current_id})")
        return

    if current_id != last_id:
        artist_name = get_artist_name()
        await post_to_channel(artist_name, latest)
        STATE_FILE.write_text(current_id, encoding="utf-8")
        logging.info(f"Опубліковано новий реліз: {latest['name']}")
    else:
        logging.info("Нових релізів немає.")


if __name__ == "__main__":
    asyncio.run(main())
