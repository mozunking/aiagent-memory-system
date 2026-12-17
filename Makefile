.PHONY: test audit links secrets smoke lint

test:
	python3 -m unittest discover -s tests -v

audit:
	PYTHONPATH=. python3 -m agentmem -C examples/vault audit --strict

links:
	python3 scripts/check_links.py

secrets:
	python3 scripts/secret_scan.py

smoke:
	bash scripts/smoke.sh

lint:
	python3 -m compileall -q agentmem scripts tests

check: lint test audit links secrets smoke
