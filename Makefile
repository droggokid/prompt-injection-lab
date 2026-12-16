.PHONY: check run down

check:
	docker compose run --rm lab

run:
	docker compose run --rm lab python -u agent.py

down:
	docker compose down
