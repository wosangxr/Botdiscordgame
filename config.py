import os
from dataclasses import dataclass
from pathlib import Path
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent
load_dotenv(BASE_DIR / ".env")


@dataclass(frozen=True)
class Config:
    discord_token: str
    owner_id: int
    guild_id: int
    database_url: str
    image_channel_id: int | None


def _require_int(name: str) -> int:
    raw = os.getenv(name, "").strip()
    if not raw or not raw.isdigit():
        raise RuntimeError(f"กรุณากำหนดค่า {name} ในไฟล์ .env ให้ถูกต้อง (ต้องเป็นตัวเลข ID)")
    return int(raw)


def _optional_int(name: str) -> int | None:
    raw = os.getenv(name, "").strip()
    if not raw:
        return None
    if not raw.isdigit():
        raise RuntimeError(f"ค่า {name} ในไฟล์ .env ต้องเป็นตัวเลข Channel ID หรือเว้นว่างไว้")
    return int(raw)


def load_config() -> Config:
    token = os.getenv("DISCORD_TOKEN", "").strip()
    if not token:
        raise RuntimeError("กรุณากำหนดค่า DISCORD_TOKEN ในไฟล์ .env")

    database_url = os.getenv("DATABASE_URL", "").strip()
    if not database_url:
        raise RuntimeError("กรุณากำหนดค่า DATABASE_URL (Neon PostgreSQL) ในไฟล์ .env")

    return Config(
        discord_token=token,
        owner_id=_require_int("OWNER_ID"),
        guild_id=_require_int("GUILD_ID"),
        database_url=database_url,
        image_channel_id=_optional_int("IMAGE_CHANNEL_ID"),
    )
