from dataclasses import dataclass, field
from typing import Any


@dataclass
class ParsedPage:
    page_number: int
    text: str
    tables: list[dict[str, Any]] = field(default_factory=list)
    image_bytes: bytes = b""
    is_scanned: bool = False


@dataclass
class ParsedDocument:
    pages: list[ParsedPage]
    source_type: str
