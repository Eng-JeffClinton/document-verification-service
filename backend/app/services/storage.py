"""
Document storage abstraction. `LocalDocumentStorage` stands in for Amazon S3
during local development. To move to real S3 later, write an `S3DocumentStorage`
with the same two methods and swap it in `get_document_storage()` — nothing
else in the codebase needs to change.
"""

from pathlib import Path

from app.core.config import settings


class LocalDocumentStorage:
    def __init__(self, base_dir: str):
        self.base_dir = Path(base_dir)

    def _path_for(self, institution_id: str, document_id: str) -> Path:
        return self.base_dir / institution_id / f"{document_id}.pdf"

    def save(self, institution_id: str, document_id: str, content: bytes) -> str:
        path = self._path_for(institution_id, document_id)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return str(path)

    def read(self, path: str) -> bytes:
        return Path(path).read_bytes()


def get_document_storage() -> LocalDocumentStorage:
    return LocalDocumentStorage(settings.documents_dir)
