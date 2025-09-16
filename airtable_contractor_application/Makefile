.PHONY: build run test

build:
	docker build -t airtable-pipeline .

run:
	docker run --env-file .env --rm airtable-pipeline

test:
	pytest -q
