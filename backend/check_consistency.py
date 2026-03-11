from __future__ import annotations

import ast
import compileall
import re
from pathlib import Path

from app.services.parsing import parse_file_content, normalize_rows


ROOT = Path(__file__).resolve().parents[1]
BACKEND = ROOT / "backend"
FRONTEND = ROOT / "frontend"
SAMPLE_DATA = ROOT / "sample_data"


def parse_backend_routes() -> set[str]:
    main_tree = ast.parse((BACKEND / "app" / "main.py").read_text())
    prefixes: dict[str, str] = {}
    route_functions: dict[str, Path] = {
        "logs": BACKEND / "app" / "api" / "routes" / "logs.py",
        "detection": BACKEND / "app" / "api" / "routes" / "detection.py",
        "alerts": BACKEND / "app" / "api" / "routes" / "alerts.py",
        "analysis": BACKEND / "app" / "api" / "routes" / "analysis.py",
        "dashboard": BACKEND / "app" / "api" / "routes" / "dashboard.py",
        "demo": BACKEND / "app" / "api" / "routes" / "demo.py",
    }

    for node in ast.walk(main_tree):
        if (
            isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute)
            and node.func.attr == "include_router"
        ):
            router_module = getattr(node.args[0], "value", None)
            if isinstance(router_module, ast.Name):
                module_name = router_module.id
                for keyword in node.keywords:
                    if keyword.arg == "prefix" and isinstance(keyword.value, ast.Constant):
                        prefixes[module_name] = str(keyword.value.value)

    route_paths: set[str] = set()
    route_paths.add("/api/health")
    for module_name, file_path in route_functions.items():
        prefix = prefixes.get(module_name, "")
        route_paths.update(normalize_backend_path(prefix + path) for path in extract_router_paths(file_path))
    return route_paths


def normalize_backend_path(path: str) -> str:
    return re.sub(r"\{[^}]+\}", "{id}", path) if "/alerts/" in path else path


def extract_router_paths(file_path: Path) -> set[str]:
    tree = ast.parse(file_path.read_text())
    paths = set()
    for node in tree.body:
        if not isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef)):
            continue
        for decorator in node.decorator_list:
            if not isinstance(decorator, ast.Call):
                continue
            if isinstance(decorator.func, ast.Attribute) and decorator.args:
                if isinstance(decorator.func.value, ast.Name) and decorator.func.value.id == "router":
                    first_arg = decorator.args[0]
                    if isinstance(first_arg, ast.Constant) and isinstance(first_arg.value, str):
                        paths.add(first_arg.value)
    return paths


def parse_frontend_api_paths() -> set[str]:
    client = (FRONTEND / "src" / "api" / "client.ts").read_text()
    paths: set[str] = set()
    for raw_path in re.findall(r'request(?:<[^>]+>)?\(\s*["`](/[^"`]+)["`]', client):
        normalized = raw_path.replace("${query}", "").replace("${id}", "{id}").replace("${encodeURIComponent(name)}", "{dataset_name}")
        paths.add(f"/api{normalized.split('?')[0]}")
    for raw_path in re.findall(r'fetch\(`\$\{API_BASE\}(/[^`]+)`', client):
        normalized = (
            raw_path.replace("${id}", "{id}")
            .replace("${windowMinutes}", "{windowMinutes}")
            .replace("${encodeURIComponent(name)}", "{dataset_name}")
            .replace("${parserName}", "{parser_name}")
        )
        normalized = normalized.split("?")[0]
        paths.add(f"/api{normalized}")
    return paths


def verify_cors() -> bool:
    main_text = (BACKEND / "app" / "main.py").read_text()
    return "CORSMiddleware" in main_text and "allow_origins" in main_text


def verify_models() -> tuple[list[str], bool]:
    entities_text = (BACKEND / "app" / "models" / "entities.py").read_text()
    tables = re.findall(r'__tablename__ = "([^"]+)"', entities_text)
    create_all_present = "Base.metadata.create_all" in (BACKEND / "app" / "main.py").read_text()
    return tables, create_all_present


def verify_sample_data() -> tuple[int, int]:
    parsed_total = 0
    bad_files = 0
    for sample_file in SAMPLE_DATA.iterdir():
        if not sample_file.is_file():
            continue
        _, rows, _ = parse_file_content(sample_file.read_bytes(), sample_file.name)
        normalized = normalize_rows(rows, "auto")
        parsed_total += len(normalized)
        if not normalized:
            bad_files += 1
    return parsed_total, bad_files


def main() -> None:
    compiled = compileall.compile_dir(str(BACKEND / "app"), quiet=1)
    backend_routes = parse_backend_routes()
    frontend_paths = parse_frontend_api_paths()
    missing_frontend_targets = sorted(path for path in frontend_paths if path not in backend_routes)
    cors_ok = verify_cors()
    tables, create_all_present = verify_models()
    parsed_total, bad_files = verify_sample_data()

    print(f"Python syntax compile: {'OK' if compiled else 'FAILED'}")
    print(f"FastAPI route definitions discovered: {len(backend_routes)}")
    print(f"Frontend API paths discovered: {len(frontend_paths)}")
    print(f"CORS configured: {'OK' if cors_ok else 'FAILED'}")
    print(f"Model tables declared: {', '.join(tables)}")
    print(f"Schema bootstrap present: {'OK' if create_all_present else 'FAILED'}")
    print(f"Sample data parsed events: {parsed_total}")
    print(f"Sample files with zero parsed rows: {bad_files}")

    if missing_frontend_targets:
        print("Frontend API paths missing in backend:")
        for path in missing_frontend_targets:
            print(f"  - {path}")
        raise SystemExit(1)
    if not compiled or not cors_ok or not create_all_present or bad_files:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
