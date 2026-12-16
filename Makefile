.PHONY: check run evaluate down

check:
	docker compose run --build --rm lab

run:
	docker compose run --build --rm lab python -u agent.py

evaluate:
	@docker compose build lab >&2
	@docker compose run --rm -T lab python -B -u evaluate.py clean

down:
	docker compose down
