.PHONY: setup up down logs test test-unidad test-apim cliente claves docs

setup: ## Genera credenciales de desarrollo; nunca sobrescribe las existentes.
	@if [ -f .env ]; then echo ".env ya existe: no se toca"; else \
	docker compose run --rm --no-deps --build --user "$$(id -u):$$(id -g)" -v "$(CURDIR):/salida" tokens \
	  python -m app.cli inicializar --solo-tokens --catalogo /salida/clientes.catalogo.json \
	  --salida-env /salida/.env --salida-credenciales /salida/credenciales-locales.json; fi

up: setup ## Solo levanta el emisor en localhost:8000.
	docker compose up -d --build tokens

down:
	docker compose down

logs:
	docker compose logs -f tokens

test: test-unidad test-apim

test-unidad:
	docker compose --profile test run --rm --build tokens-pruebas

test-apim:
	python3 -m unittest discover -s apim/tests

cliente:
	docker compose run --rm --no-deps --build tokens python -m app.cli cliente "$(ID)" --alcances "$(ALCANCES)"

claves: ## Imprime también la llave privada. No ejecutar en terminales/logs compartidos.
	docker compose run --rm --no-deps --build tokens python -m app.cli claves

docs:
	python3 scripts/generar_docs.py
