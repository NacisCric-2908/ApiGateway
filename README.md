# Gateway Rodar: Azure API Management + emisor de tokens

**Azure API Management (APIM) es el único gateway.** Este repositorio despliega únicamente el emisor FastAPI `rodar-tokens` en Azure Container Apps. Las APIs CRUD/MID y la instancia de APIM son recursos existentes; no se crean ni se alteran automáticamente.

```text
POST /token                 Cliente ─► APIM ─► rodar-tokens
GET /flota/vehiculos        Cliente ─► APIM ─► Flota CRUD
                                     valida JWT y alcance
```

- [Desplegar en Azure paso a paso, sin Azure CLI](docs/despliegue-azure.md)
- [Consumir la API](docs/consumo.md) · [Rutas y permisos](docs/rutas.md) · [Postman](docs/rodar-gateway.postman_collection.json)
- [Administrar clientes y rotar llaves](docs/operacion.md)

## Probar en local

```bash
make up                   # o make setup && docker compose up -d --build tokens
curl -fsS http://localhost:8000/health
curl -fsS http://localhost:8000/.well-known/jwks.json
make test                 # Docker para el emisor; Python 3 para las plantillas APIM
make down
```

`make setup` genera `.env` y `credenciales-locales.json` para desarrollo; no los subas a Git. `make up` no levanta APIM ni APIs de negocio. Si no tienes `make`, las pruebas se ejecutan con `docker compose --profile test run --rm --build tokens-pruebas` y `python3 -m unittest discover -s apim/tests`.

| Ubicación | Responsabilidad |
| --- | --- |
| [`tokens/`](tokens/) | Registro de clientes, generación RSA, emisión JWT y pruebas. |
| [`clientes.catalogo.json`](clientes.catalogo.json) | Clientes y permisos previstos, sin credenciales. |
| [`apim/`](apim/) | Plantillas XML y generador de políticas desde el catálogo de rutas. |
| [`gateway/settings/`](gateway/settings/) | Catálogos de rutas, servicios y límites del diseño original. |
| [`infra/app.bicep`](infra/app.bicep) | Plantilla opcional que solo crea/actualiza `rodar-tokens`. |
| [`.github/workflows/cd.yml`](.github/workflows/cd.yml) | Prepara la imagen en una fusión a `main`; ACR y Azure se operan manualmente. |

Los archivos de KrakenD, `docker-compose.krakend.yml`, `simuladores/` y `pruebas/` se conservan como referencia histórica. No los construye ni ejecuta el flujo de APIM. `make docs` regenera el catálogo Markdown y la colección de Postman.
