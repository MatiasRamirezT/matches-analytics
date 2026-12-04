import logging
import os
import re
from io import BytesIO
from functools import lru_cache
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
    name = f"{uuid4().hex}.png"
    if settings.LOGO_STORAGE == "s3":
        object_request("put_object", name, Body=data, ContentType="image/png")
        return name
    directory = settings.LOGO_DIR
    directory.mkdir(parents=True, exist_ok=True)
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


@lru_cache(maxsize=1)
def storage_client():
    import boto3
    from botocore.config import Config

    return boto3.client(
        "s3", endpoint_url=os.environ["LOGO_S3_ENDPOINT"],
        region_name=os.environ["LOGO_S3_REGION"],
        aws_access_key_id=os.environ["LOGO_S3_ACCESS_KEY"],
        aws_secret_access_key=os.environ["LOGO_S3_SECRET_KEY"],
        config=Config(signature_version="s3v4", s3={"addressing_style": "path"}),
    )


def object_request(operation, name, **kwargs):
    from botocore.exceptions import BotoCoreError, ClientError

    try:
        return getattr(storage_client(), operation)(Bucket=settings.LOGO_BUCKET, Key=name, **kwargs)
    except ClientError as exc:
        if operation == "get_object" and exc.response["Error"]["Code"] in {"NoSuchKey", "404", "NotFound"}:
            raise FileNotFoundError(name) from exc
        raise HTTPException(503, "Almacenamiento de escudos no disponible.") from exc
    except (KeyError, BotoCoreError) as exc:
        raise HTTPException(503, "Almacenamiento de escudos no disponible.") from exc


def read_logo_bytes(name: str | None) -> bytes:
    path = managed_path(name)
    if path is None:
        raise FileNotFoundError
    if settings.LOGO_STORAGE == "s3":
        body = object_request("get_object", name)["Body"]
        try:
            return body.read()
        finally:
            body.close()
    return path.read_bytes()


def discard_logo(name: str | None) -> None:
    path = managed_path(name)
    if path:
        try:
            if settings.LOGO_STORAGE == "s3":
                object_request("delete_object", name)
            else:
                path.unlink(missing_ok=True)
        except (OSError, HTTPException):
            logging.getLogger(__name__).warning("No se pudo retirar un escudo en desuso.")
