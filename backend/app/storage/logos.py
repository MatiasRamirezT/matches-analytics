import logging
import re
from io import BytesIO
from pathlib import Path
from typing import BinaryIO
from uuid import uuid4

from fastapi import HTTPException
from PIL import Image, ImageOps, UnidentifiedImageError

from app.core.config import settings


MAX_BYTES = 2 * 1024 * 1024
MAX_PIXELS = 4096 * 4096
FORMATS = ("PNG", "JPEG", "WEBP")


def normalize_logo(stream: BinaryIO) -> bytes:
    data = stream.read(MAX_BYTES + 1)
    if len(data) > MAX_BYTES:
        raise HTTPException(413, "El escudo supera los 2 MiB.")
    try:
        with Image.open(BytesIO(data), formats=FORMATS) as image:
            if image.width * image.height > MAX_PIXELS:
                raise HTTPException(422, "La imagen supera los 16 megapíxeles permitidos.")
            image.verify()
        with Image.open(BytesIO(data), formats=FORMATS) as image:
            image.load()
            oriented = ImageOps.exif_transpose(image).convert("RGBA")
            oriented.thumbnail((512, 512))
            # Una imagen nueva conserva los píxeles y descarta los metadatos.
            clean = Image.new("RGBA", oriented.size)
            clean.paste(oriented)
            output = BytesIO()
            clean.save(output, format="PNG")
            return output.getvalue()
    except (UnidentifiedImageError, OSError, ValueError, SyntaxError, Image.DecompressionBombError) as exc:
        raise HTTPException(422, "Selecciona una imagen PNG, JPEG o WebP válida.") from exc


def store_logo(data: bytes) -> str:
    directory = settings.LOGO_DIR
    directory.mkdir(parents=True, exist_ok=True)
    name = f"{uuid4().hex}.png"
    path = directory / name
    with path.open("xb") as target:
        try:
            target.write(data)
            target.flush()
        except OSError:
            target.close()
            path.unlink(missing_ok=True)
            raise
    return name


def managed_path(name: str | None) -> Path | None:
    if name and re.fullmatch(r"[a-f0-9]{32}\.png", name):
        return settings.LOGO_DIR / name
    return None


def discard_logo(name: str | None) -> None:
    path = managed_path(name)
    if path:
        try:
            path.unlink(missing_ok=True)
        except OSError:
            logging.getLogger(__name__).warning("No se pudo retirar un escudo en desuso.")
