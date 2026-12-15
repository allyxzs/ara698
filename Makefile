.PHONY: build test demo grafico serve assets check clean

build:
	./bin/ara698 --version

test:
	python3 -m unittest discover -s tests -v

demo:
	./bin/ara698 demo

grafico:
	./bin/ara698 grafico assets/grafico.svg

serve:
	./bin/ara698 serve

assets:
	python3 tools/make_assets.py

check: test
	./bin/ara698 grafico /tmp/ara698-grafico-check.svg
	diff assets/grafico.svg /tmp/ara698-grafico-check.svg
	./bin/ara698 demo > /dev/null
	./bin/ara698 publicar exemplo/eventos.json > /dev/null

clean:
	find . -name __pycache__ -type d -prune -exec rm -rf {} +
