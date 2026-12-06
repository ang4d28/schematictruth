.PHONY: test gen verify run analyze

test:
	pytest -q

gen:
	python -m schematictruth.cli gen --n 10

verify:
	@echo "Placeholder: verify dataset"

run:
	@echo "Placeholder: run benchmark"

analyze:
	@echo "Placeholder: analyze results"
