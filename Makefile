.PHONY: install data test notebook all

install:
	pip install -r requirements-dev.txt

data:
	python -m analysis.generate

test:
	pytest -v

notebook:
	python notebooks/build_notebook.py

all: data test notebook
