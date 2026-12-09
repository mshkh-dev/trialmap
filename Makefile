.PHONY: setup count ingest build demo-store test demo serve clean-check

setup:
	pip install -e .

count:
	python -m trialmap count

ingest:
	python -m trialmap ingest

build:
	python -m trialmap build

demo-store:
	python -m trialmap build --demo

test:
	pytest -q

demo:
	python -m trialmap demo

serve:
	relate serve --mcp stdio --database store/trialmap_demo.rl --read-only

clean-check:
	bash scripts/clean_clone_check.sh
