PYTHON ?= python3

.PHONY: demo check test full proof spice paper native qualify restore evidence
demo:
	$(PYTHON) -B -m tools.demo
check:
	$(PYTHON) -B -m tools.verify_release --examples
test:
	$(PYTHON) -B -m unittest discover -s tests -t . -v
	$(PYTHON) -B -m unittest discover -s extensions -t . -v
full:
	$(PYTHON) -B -m tools.verify_release --full
proof:
	$(PYTHON) -B -m tools.verify_release --examples --lean
spice:
	$(PYTHON) -B -m tools.replay_spice
paper:
	$(PYTHON) -B -m paper.render
	$(PYTHON) -B -m paper.validate

native:
	$(PYTHON) -B -m tools.verify_release --native

qualify:
	$(PYTHON) -B -S -m fork qualify examples/accelerator --out work/brief
	$(PYTHON) -B -S -m fork qualify-check examples/accelerator work/brief/decision.json

restore:
	$(PYTHON) -B -m tools.restore --download

evidence:
	$(PYTHON) -B -S -m extensions.build --out work/fork-evidence.pyz
	$(PYTHON) -I -B -S work/fork-evidence.pyz pair
