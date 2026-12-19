"""Use local text only to identify a candidate from the existing brand index."""

import re
import subprocess
from io import BytesIO
from threading import Lock

from PIL import Image
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app.db import VAR
from app.kb.projection import Snapshot

HELPER = VAR / "garment-ocr"
_SLOT = Lock()


def normalize(text: str) -> str:
    return re.sub(r"\s+", "", text.casefold())


def match_name(lines: list[str], names: list[str]) -> str | None:
    tokens = {normalize(line) for line in lines if 4 <= len(normalize(line)) <= 48}
    matches = {name for name in names if normalize(name) in tokens}
    return matches.pop() if len(matches) == 1 else None


def brand_hint(engine: Engine, rgb: Image.Image) -> str | None:
    if not HELPER.is_file() or not _SLOT.acquire(blocking=False):
        return None
    try:
        buf = BytesIO()
        rgb.save(buf, "PNG")
        output = (
            subprocess.run(
                [str(HELPER)], input=buf.getvalue(), capture_output=True, check=True, timeout=3
            )
            .stdout.decode()
            .splitlines()
        )
        if not output:
            return None
        with Session(engine) as db:
            snapshot = Snapshot(db)
            names = [
                snapshot.records[k]["name"]
                for k in snapshot.of("brand")
                if snapshot.fact(k, "/identity")
            ]
        return match_name(output, names)
    except (subprocess.SubprocessError, OSError, UnicodeError):
        return None
    finally:
        _SLOT.release()
