# 1. ¿Qué es esto? (explicado desde cero)

## La idea con un ejemplo de la vida real

Imagine un **edificio de oficinas** con tres oficinas y una portería:

```mermaid
flowchart LR
    P["Persona que llega<br/>(Postman, una app)"] --> R{{"Portería<br/>= GATEWAY"}}
    R --> F["Oficina Flota<br/>(vehículos)"]
    R --> V["Oficina Viajes y zonas<br/>(viajes y mapa)"]
    R --> C["Oficina Cuentas<br/>(plata)"]
```

- Nadie entra directo a una oficina: **todos pasan por la portería** (el gateway).
- El portero le pone a cada visitante una **manilla secreta** (`X-Gateway-Secret`). Si alguien se cuela sin manilla, la oficina lo saca (`401`).
- Cada oficina tiene **dos personas**:
  - el **archivista** (el **CRUD**): guarda y entrega papeles, no piensa;
  - el **jefe** (el **MID**): toma decisiones usando los papeles del archivista y, si hace falta, pregunta a otras oficinas (**siempre por la portería**).

## Las palabras que va a oír

| Palabra | Qué es, fácil | Ejemplo en Rodar |
|---|---|---|
| **API** | Un programa al que se le hacen preguntas por internet y responde con datos | "¿Qué vehículo es `veh-0014`?" → la API responde su batería y ubicación |
| **Endpoint** o **ruta** | Una "pregunta" concreta que la API sabe contestar | `GET /vehiculos/veh-0014` |
| **Método HTTP** | El verbo de la pregunta | `GET` = leer · `POST` = crear · `PATCH` = cambiar un pedazo · `PUT` = reemplazar · `DELETE` = borrar |
| **Código de estado** | Un número que dice cómo le fue | `200` bien · `201` creado · `400` mandó algo mal · `401` sin permiso · `404` no existe · `409` choca con algo (p. ej. vehículo ocupado) · `500` el servidor se rompió · `503` un servicio del que depende está caído |
| **JSON** | El formato de los datos: llaves y valores | `{"id": "veh-0014", "bateriaPct": 81}` |
| **CRUD** | API que solo **C**rea, **R**ee (lee), act**U**aliza y **D**elete (borra) datos. No tiene reglas de negocio | CRUD de Flota: guarda vehículos |
| **MID** | API "del medio" con la **lógica**: combina datos de varios lados y decide | MID de Viajes: "¿puede este usuario iniciar un viaje?" |
| **Gateway** | La portería. Una sola URL para todo; reparte cada petición al servicio correcto | `https://rodar-api-gateway.azure-api.net` |
| **Prefijo** | La primera parte de la ruta, que le dice al gateway a qué oficina va | `/flota`, `/viajes`, `/cuentas` |
| **Contrato (OpenAPI)** | El "menú" de la API: qué rutas hay, qué recibe y qué devuelve. Es un archivo `.json` o `.yaml` | `ApiFlota/docs/openapi.json` |
| **Swagger** | La página web que muestra el contrato y deja probarlo | `/docs` de cada servicio |
| **Token** | Una "boleta" con permisos que se pide antes de entrar. **Hoy el gateway no la pide** | Diseñado en el repo `ApiGateway`, apagado en Azure |
| **Alcance (scope)** | Qué permite la boleta | `vehiculos:leer` |
| **Secreto del gateway** | La manilla: una cabecera que solo el gateway conoce | `X-Gateway-Secret` |
| **API de tercero** | Una API que no es nuestra y usamos gratis | Open-Meteo (clima), Nominatim (direcciones), Stripe (pagos de prueba) |
| **Docker** | Una "caja" que lleva el programa con todo lo que necesita. Corre igual en cualquier computador | `make up`, `make test` |
| **Contenedor en Azure** (Container App) | Esa caja corriendo en la nube de Microsoft | `flota-crud`, `viajes-mid`… |
| **Arranque en frío** | Si nadie usa un servicio, Azure lo apaga para no cobrar. La primera llamada lo despierta y tarda de 10 a 25 s | La primera recomendación tarda |

## Los 6 servicios y el gateway

```mermaid
flowchart TB
    GW{{"GATEWAY<br/>Azure API Management<br/>rodar-api-gateway.azure-api.net"}}

    subgraph Flota["Equipo Flota · Python · MongoDB"]
        FC["CRUD Flota<br/>vehículos, localidades,<br/>clima, dirección"]
        FM["MID Flota<br/>recomendar vehículo,<br/>alertas"]
    end
    subgraph Viajes["Equipo Viajes y zonas · Python · PostGIS"]
        VC["CRUD Viajes<br/>viajes y zonas"]
        VM["MID Viajes<br/>iniciar y finalizar viaje"]
    end
    subgraph Cuentas["Equipo Cuentas · Java · PostgreSQL"]
        CC["CRUD Cuentas<br/>usuarios, billetera,<br/>movimientos, liquidaciones"]
        CM["MID Cuentas<br/>cobrar viaje, resumen<br/>de gasto, recargas Stripe"]
    end

    GW --- FC & FM & VC & VM & CC & CM
```

| Servicio | Lo que hace, en una frase |
|---|---|
| CRUD Flota | Sabe dónde está cada vehículo, su batería y si está libre. Solo acepta puntos dentro de Bogotá |
| MID Flota | "Dame los 3 mejores vehículos cerca de aquí" y "¿qué vehículos necesitan atención?" |
| CRUD Viajes | Guarda los viajes y las zonas del mapa. Dice si un punto está en una zona |
| MID Viajes | El que manda en un viaje: revisa saldo, aparta el vehículo, crea el viaje y al final lo cobra |
| CRUD Cuentas | Guarda usuarios (por cédula), su billetera y cada movimiento de plata |
| MID Cuentas | Calcula cuánto cuesta un viaje y lo descuenta de la billetera |

## Datos de ejemplo que ya existen

| Qué | Valor | Para qué sirve |
|---|---|---|
| Usuario con plata | `1000000003` (Camila, 20 000 COP) | Iniciar un viaje |
| Usuario sin plata | `1000000001` (0 COP) | Ver el error `saldo_insuficiente` |
| Vehículo | `veh-0014` (bicicleta, 81 % de batería) | Consultar y reservar |
| Un punto con vehículos cerca | `lat=4.711`, `lng=-74.0721` (Suba) | Pedir recomendaciones |
| Punto en zona con recargo | `lat=4.711`, `lng=-74.0702` | Terminar un viaje y ver el +20 % |
| Punto en zona prohibida | `lat=4.711`, `lng=-74.07165` | Ver la multa / alerta |

Los usuarios se identifican con la **cédula**, los viajes con un **número** (`7`) y los vehículos con un texto (`veh-0001`).

## Dos trampas que confunden a todos

1. **Latitud y longitud al revés.** En la URL van separadas (`lat=4.711&lng=-74.0721`). Pero dentro del JSON (GeoJSON) van **primero la longitud**: `[-74.0721, 4.711]`. Bogotá: latitud ≈ 4.7, longitud ≈ -74.
2. **El gateway quita el prefijo.** Si usted llama `https://rodar-api-gateway.azure-api.net/flota/vehiculos`, al CRUD de Flota le llega `/vehiculos`. Por eso hay rutas que se ven "repetidas", como `/viajes/viajes/7`: el primer `viajes` es la oficina, el segundo es la ruta.

Siguiente: [2-COMO-SE-CONECTA.md](2-COMO-SE-CONECTA.md).
