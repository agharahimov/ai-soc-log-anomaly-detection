from pathlib import Path

from sqlalchemy.orm import Session

from app.services.ingestion import ingest_uploaded_file


def sample_directory() -> Path:
    for parent in Path(__file__).resolve().parents:
        candidate = parent / "sample_data"
        if candidate.exists():
            return candidate
    return Path(__file__).resolve().parents[2] / "sample_data"


def list_datasets() -> list[dict]:
    files = []
    for path in sorted(sample_directory().glob("*")):
        if path.is_file():
            files.append({"name": path.name, "format": path.suffix.lstrip(".") or "text"})
    return files


def load_dataset(db: Session, dataset_name: str, parser_name: str = "auto") -> dict:
    path = sample_directory() / dataset_name
    if not path.exists():
        raise FileNotFoundError(dataset_name)
    return ingest_uploaded_file(db, path.name, path.read_bytes(), parser_name=parser_name)
