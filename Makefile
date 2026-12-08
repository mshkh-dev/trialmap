.PHONY: setup count ingest build demo-store test demo serve clean-check

setup:
	pip install -e .

count:
	trialmap count

ingest:
	trialmap ingest

build:
	trialmap build

demo-store:
	trialmap build --demo

test:
	pytest -q

demo:
	trialmap demo

serve:
	relate serve --mcp stdio --database store/trialmap_demo.rl --read-only

clean-check:
	bash scripts/clean_clone_check.sh
