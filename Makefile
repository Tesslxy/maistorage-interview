.PHONY: install test run docker-up docker-down

install:
	python3 -m pip install -r requirements-dev.txt -r frontend/requirements.txt

test:
	python3 -m pytest -q

run:
	docker compose up --build

docker-up:
	docker compose up --build -d

docker-down:
	docker compose down
