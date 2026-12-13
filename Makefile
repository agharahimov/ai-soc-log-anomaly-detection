.PHONY: dev backend-dev frontend-dev check

dev:
	docker compose up --build

backend-dev:
	cd backend && python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000

frontend-dev:
	npm --prefix frontend run dev

check:
	cd backend && python check_consistency.py
