.PHONY: check run down

check:
	docker compose run --build --rm lab

run:
	docker compose run --build --rm lab python -u agent.py

down:
	docker compose down
