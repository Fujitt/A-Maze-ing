PYTHON ?= python3
CONFIG ?= config.txt

.PHONY: install run debug clean lint lint-strict build test

install:
	$(PYTHON) -m pip install -e '.[dev]'

run:
	$(PYTHON) a_maze_ing.py $(CONFIG)

debug:
	$(PYTHON) -m pdb a_maze_ing.py $(CONFIG)

clean:
	$(PYTHON) -c "import pathlib,shutil; [shutil.rmtree(p,ignore_errors=True) for p in pathlib.Path('.').rglob('__pycache__') if '.venv' not in p.parts]; [shutil.rmtree(p,ignore_errors=True) for p in [pathlib.Path('build'),pathlib.Path('.mypy_cache'),pathlib.Path('.pytest_cache'),pathlib.Path('mazegen.egg-info')]]"

lint:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy . --warn-return-any --warn-unused-ignores --ignore-missing-imports --disallow-untyped-defs --check-untyped-defs

lint-strict:
	$(PYTHON) -m flake8 .
	$(PYTHON) -m mypy . --strict

build:
	$(PYTHON) -m build --outdir .

test:
	$(PYTHON) -m unittest discover -s tests -v
