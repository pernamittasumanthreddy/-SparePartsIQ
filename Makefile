.PHONY: run test migrate seed docker-up docker-down

run:
	python manage.py runserver

test:
	pytest -q

migrate:
	python manage.py migrate

seed:
	python manage.py seed_data

docker-up:
	docker compose up --build

docker-down:
	docker compose down

lint:
	ruff check .
