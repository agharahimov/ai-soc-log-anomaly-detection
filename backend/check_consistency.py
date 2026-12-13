"""Check frontend API paths against FastAPI's registered routes and parse all samples."""
import re
from pathlib import Path

from app.main import app
from app.services.demo_data import dataset_paths
from app.services.parsing import normalize_rows, parse_file_content

ROOT = Path(__file__).resolve().parents[1]
SAMPLE_COUNTS = {
    "brute_force_attack.jsonl": 8,
    "lateral_movement_sequence.log": 6,
    "low_and_slow_evasion.log": 13,
    "noisy_admin_activity.csv": 10,
    "normal_auth_activity.csv": 8,
    "unusual_login_ip.jsonl": 4,
}


def frontend_paths() -> set[str]:
    source = (ROOT / "frontend/src/api/client.ts").read_text()
    paths = re.findall(r'request(?:<[^>]+>)?\(\s*["`](/[^"`]+)["`]', source)
    return {
        "/api" + re.sub(r"\$\{[^}]+\}", "{}", path.split("?")[0].replace("${query}", ""))
        for path in paths
    }


def main():
    declared = app.openapi()["paths"]
    backend = {re.sub(r"\{[^}]+\}", "{}", path) for path in declared}
    frontend = frontend_paths()
    if not frontend or frontend != backend - {"/api/health"}:
        raise SystemExit(f"API path mismatch: frontend-only={frontend - backend}, API-only={backend - frontend}")
    print(f"Frontend paths matched: {len(frontend)} of {len(declared)} FastAPI paths (health excluded)")

    datasets = dataset_paths()
    if datasets.keys() != SAMPLE_COUNTS.keys():
        raise SystemExit("Bundled dataset names changed")
    for name, path in datasets.items():
        _, rows, metadata = parse_file_content(path.read_bytes(), name)
        events = normalize_rows(rows, "auto")
        if len(events) != SAMPLE_COUNTS[name] or metadata["malformed_rows"]:
            raise SystemExit(f"Unexpected sample parse result: {name}")
        print(f"{name}: {len(events)} normalized events")
    print(f"Total: {sum(SAMPLE_COUNTS.values())} events across {len(datasets)} datasets")


if __name__ == "__main__":
    main()
