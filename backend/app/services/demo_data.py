import os
from pathlib import Path

from sqlalchemy.orm import Session

from app.services.ingestion import ingest_uploaded_file
from app.services.parsing import FORMATS


def sample_directory() -> Path:
    return Path(os.getenv("SOC_SAMPLE_DIR", Path(__file__).resolve().parents[3] / "sample_data"))


def dataset_paths() -> dict[str, Path]:
    return {
        path.name: path
        for path in sorted(sample_directory().glob("*"))
        if path.is_file() and not path.is_symlink() and path.suffix.lower() in FORMATS
    }


def list_datasets() -> list[dict]:
    return [{"name": path.name, "format": path.suffix[1:]} for path in dataset_paths().values()]


def load_dataset(db: Session, dataset_name: str, parser_name: str = "auto") -> dict:
    path = dataset_paths().get(dataset_name)
    if path is None:
        raise FileNotFoundError(dataset_name)
    return ingest_uploaded_file(db, path.name, path.read_bytes(), parser_name=parser_name)
