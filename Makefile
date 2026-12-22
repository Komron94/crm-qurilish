.PHONY: up dev down logs test migrate bootstrap
up:
	docker compose up -d --build
dev:
	docker compose -f docker-compose.yml -f docker-compose.dev.yml up --build
down:
	docker compose down
logs:
	docker compose logs -f
test:
	cd backend && uv run pytest
migrate:
	docker compose run --rm migrate
bootstrap:
	docker compose run --rm app python -m app.bootstrap
