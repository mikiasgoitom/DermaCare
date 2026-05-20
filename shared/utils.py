import os
import uuid
from pathlib import Path

from fastapi import UploadFile
from sqlalchemy import Select


def paginate(query: Select, page: int = 1, limit: int = 20) -> Select:
    """Apply offset/limit pagination to a SQLAlchemy select statement."""
    return query.offset((page - 1) * limit).limit(limit)


def standard_response(data, meta: dict | None = None) -> dict:
    """Wrap data in the standard success envelope."""
    resp: dict = {"success": True, "data": data}
    if meta is not None:
        resp["meta"] = meta
    return resp


def error_response(code: str, message: str) -> dict:
    """Wrap an error in the standard error envelope."""
    return {"success": False, "error": {"code": code, "message": message}}


async def file_save(upload: UploadFile, directory: str, filename: str | None = None) -> str:
    """Save an uploaded file to *directory* and return the relative path."""
    Path(directory).mkdir(parents=True, exist_ok=True)
    if filename is None:
        ext = Path(upload.filename or "file").suffix
        filename = f"{uuid.uuid4().hex}{ext}"
    dest = os.path.join(directory, filename)
    content = await upload.read()
    with open(dest, "wb") as f:
        f.write(content)
    return dest
