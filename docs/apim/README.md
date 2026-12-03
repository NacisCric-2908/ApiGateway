# Rodar en Azure API Management

Esta guía reúne las operaciones de Flota, Viajes y Zonas y Cuentas a través del gateway de Rodar. Cada operación incluye un ejemplo con `curl`, el cuerpo aplicable y el resultado que se puede comprobar en Postman.

**Verificación del 3 de diciembre de 2026.** El viaje de prueba `8` se inició, reservó el vehículo, se cerró en Parqueo Sur y descontó 500 COP. El saldo pasó de 20 000 a 19 500 COP. El débito y el resumen mensual coincidieron con la liquidación. Al terminar se eliminó el vehículo de prueba y se desactivó el usuario de prueba. El viaje y su historial contable quedaron registrados.

- [URLs y preparación](#urls-y-preparación)
- [Catálogo de peticiones](#catálogo-de-peticiones)
- [Flujo E2E](#flujo-e2e)
- [Interpretar las respuestas](#interpretar-las-respuestas)

## URLs y preparación

| Variable | URL en APIM |
| --- | --- |
| `GATEWAY_URL` | `https://rodar-api-gateway.azure-api.net` |
| `CUENTAS_CRUD_URL` | `https://rodar-api-gateway.azure-api.net/cuentas` |
| `CUENTAS_MID_URL` | `https://rodar-api-gateway.azure-api.net/liquidacion` |
| `FLOTA_CRUD_URL` | `https://rodar-api-gateway.azure-api.net/flota` |
| `FLOTA_MID_URL` | `https://rodar-api-gateway.azure-api.net/flota-mid` |
| `VIAJES_CRUD_URL` | `https://rodar-api-gateway.azure-api.net/viajes` |
| `VIAJES_MID_URL` | `https://rodar-api-gateway.azure-api.net/viaje-mid` |
| `TOKENS_URL` | `https://rodar-api-gateway.azure-api.net/token` · referencia opcional |

Las llamadas verificadas funcionaron con **No Auth** y sin llave de suscripción. APIM agrega el `X-Gateway-Secret` cuando el backend lo requiere. Si se habilita una suscripción en APIM, agrega `Ocp-Apim-Subscription-Key` con la llave asignada por el equipo.

### Postman

1. Usa **Import** y selecciona la [colección Rodar · Azure API Management](rodar-apim.postman_collection.json).
2. Selecciona **Lecturas publicadas** y envía una petición o ejecuta la carpeta con **Run folder**. Revisa el estado HTTP y **Test Results**. Las pruebas comprueban el código y los campos relevantes de cada respuesta.
3. Para una escritura individual, abre **Operaciones de escritura** y completa las variables de prueba que usa la petición. El cuerpo ya está cargado. Las peticiones de creación de viaje, zona y liquidación guardan sus identificadores en las variables de la colección. Ejecuta estas operaciones de forma individual con datos de prueba.
4. Para copiar una petición a mano, usa el método y la ruta de la tabla, antepone `GATEWAY_URL` y agrega los filtros en **Params**. En **Body → raw → JSON**, copia el cuerpo de la colección o el JSON de `--data` del ejemplo. Si copias de `curl`, sustituye `${VARIABLE}` por su valor y quita las barras inversas que preceden a las comillas. `GET` y `DELETE` se envían sin cuerpo.

### curl

En Windows, pega los bloques en Git Bash o WSL. `-i` muestra el estado HTTP y los encabezados junto con el cuerpo de la respuesta.

```bash
GATEWAY_URL=https://rodar-api-gateway.azure-api.net
CUENTAS_CRUD_URL="$GATEWAY_URL/cuentas"
CUENTAS_MID_URL="$GATEWAY_URL/liquidacion"
FLOTA_CRUD_URL="$GATEWAY_URL/flota"
FLOTA_MID_URL="$GATEWAY_URL/flota-mid"
VIAJES_CRUD_URL="$GATEWAY_URL/viajes"
VIAJES_MID_URL="$GATEWAY_URL/viaje-mid"
TOKENS_URL="$GATEWAY_URL/token"

VEHICULO_LECTURA=veh-0014
CEDULA_LECTURA=1000000003
VIAJE_LECTURA_ID=8
MES=2026-12
```

Para las escrituras individuales, define las variables que use el ejemplo. Estos valores ilustran el formato y el orden en el que se obtienen los identificadores.

| Variables | Valores y origen |
| --- | --- |
| `VEHICULO_PRUEBA`, `CEDULA_PRUEBA`, `CORREO_PRUEBA` | Identificadores nuevos de prueba. Ejemplos `veh-apim-demo-01`, `900000000000012345` y `rodar-apim-demo-01@example.com`. |
| `REFERENCIA_PRUEBA` | Referencia única para cada movimiento. Ejemplo `apim-demo-recarga-01`. Repetir la misma referencia devuelve el movimiento registrado. |
| `VIAJE_PRUEBA_ID`, `ZONA_PRUEBA_ID`, `LIQUIDACION_PRUEBA_ID` | Toma el ID de la respuesta de creación. El de la liquidación es un UUID. |
| `INICIO_EN` | Fecha con zona horaria en formato RFC 3339, por ejemplo `2026-12-03T07:00:00Z`. |
| `MES` | Mes de la consulta en formato `AAAA-MM`. |

## Catálogo de peticiones

**Resultado en Azure** indica la comprobación del 3 de diciembre de 2026. **Por contrato** indica un ejemplo cotejado con el OpenAPI o el código del backend. Los valores de respuesta dependen de los datos y del estado de las integraciones.

### Flota CRUD

En GeoJSON el orden es `[longitud, latitud]`. En la URL usa `lat` y `lng` juntos. La primera página es `pagina=1`.

| Método y ruta pública | HTTP esperado y comprobación | Resultado en Azure |
| --- | --- | --- |
| `GET /flota/health` | `200`. `estado: "ok"` | 200 |
| `GET /flota/vehiculos?lat=4.711&lng=-74.0721&radioMetros=300&estado=disponible&tamano=2` | `200`. `items[]`, paginación y `distanciaMetros` para la búsqueda por cercanía. Filtros adicionales como `tipo`, `bateriaMin`, `localidad` y `pagina`. | 200 |
| `GET /flota/vehiculos/{{VEHICULO_LECTURA}}` | `200`. ID, estado, batería y ubicación. | 200 |
| `GET /flota/localidades` | `200`. Array de localidades con código, nombre, área y conteo de vehículos. | 200 |
| `GET /flota/localidades/11` | `200`. Feature GeoJSON de Suba. | 200 |
| `GET /flota/localidades/verificar?lat=4.711&lng=-74.0721` | `200`. `dentroDeBogota: true` y `localidad.codigo: "11"`. Fuera de Bogotá, `false` y `null`. | 200 |
| `GET /flota/vehiculos/{{VEHICULO_LECTURA}}/direccion` | `200`. Dirección de Nominatim y origen del dato. | 200 |
| `GET /flota/vehiculos/{{VEHICULO_LECTURA}}/clima` | `200` / `503`. Temperatura y estado del clima. En `503`, verifica `codigo: "servicio_externo_no_disponible"`. | 503 de Open-Meteo |
| `POST /flota/vehiculos` | `201`. Devuelve el vehículo creado. `id` es opcional. | 201 en el E2E |
| `PUT /flota/vehiculos/{{VEHICULO_PRUEBA}}` | `200`. Devuelve el vehículo con todos los campos reemplazados. | Por contrato |
| `PATCH /flota/vehiculos/{{VEHICULO_PRUEBA}}/estado` | `200`. Devuelve `estado: "mantenimiento"` desde `disponible`. `ubicacion` y `bateriaPct` son opcionales. Repetir el estado da `409`. | Por contrato |
| `DELETE /flota/vehiculos/{{VEHICULO_PRUEBA}}` | `204`. Sin cuerpo de respuesta. Si está `en_viaje`, devuelve `409`. | 204 en el E2E |

#### Lecturas

```bash
# Estado de Flota CRUD
curl -sS -i "${FLOTA_CRUD_URL}/health"

# Buscar vehículos
curl -sS -i "${FLOTA_CRUD_URL}/vehiculos?lat=4.711&lng=-74.0721&radioMetros=300&estado=disponible&tamano=2"

# Consultar vehículo
curl -sS -i "${FLOTA_CRUD_URL}/vehiculos/${VEHICULO_LECTURA}"

# Listar localidades
curl -sS -i "${FLOTA_CRUD_URL}/localidades"

# Consultar geometría de localidad
curl -sS -i "${FLOTA_CRUD_URL}/localidades/11"

# Verificar localidad
curl -sS -i "${FLOTA_CRUD_URL}/localidades/verificar?lat=4.711&lng=-74.0721"

# Consultar dirección
curl -sS -i "${FLOTA_CRUD_URL}/vehiculos/${VEHICULO_LECTURA}/direccion"

# Consultar clima
curl -sS -i "${FLOTA_CRUD_URL}/vehiculos/${VEHICULO_LECTURA}/clima"
```

#### Operaciones de escritura

```bash
# Crear vehículo
curl -sS -i -X POST "${FLOTA_CRUD_URL}/vehiculos" \
  -H 'Content-Type: application/json' \
  --data "{\"id\":\"${VEHICULO_PRUEBA}\",\"tipo\":\"bicicleta\",\"bateriaPct\":85,\"estado\":\"disponible\",\"ubicacion\":{\"type\":\"Point\",\"coordinates\":[-74.07345,4.711]}}"

# Reemplazar vehículo
curl -sS -i -X PUT "${FLOTA_CRUD_URL}/vehiculos/${VEHICULO_PRUEBA}" \
  -H 'Content-Type: application/json' \
  --data '{"tipo":"bicicleta","bateriaPct":90,"estado":"disponible","ubicacion":{"type":"Point","coordinates":[-74.07345,4.711]}}'

# Cambiar estado del vehículo
curl -sS -i -X PATCH "${FLOTA_CRUD_URL}/vehiculos/${VEHICULO_PRUEBA}/estado" \
  -H 'Content-Type: application/json' \
  --data '{"estado":"mantenimiento"}'

# Eliminar vehículo
curl -sS -i -X DELETE "${FLOTA_CRUD_URL}/vehiculos/${VEHICULO_PRUEBA}"
```

### Flota MID

El path de alertas en APIM es `/flota-mid/flota/alertas`. La variante `/flota-mid/alertas` devolvió `404` de APIM.

| Método y ruta pública | HTTP esperado y comprobación | Resultado en Azure |
| --- | --- | --- |
| `GET /flota-mid/health` | `200`. `estado: "ok"` | 200 |
| `GET /flota-mid/recomendaciones/vehiculo?lat=4.711&lng=-74.0721` | `200`. Hasta tres recomendaciones con `vehiculoId`, distancia y batería. Admite `tipo` opcional. Una lista vacía puede incluir `motivo`. | 200 |
| `GET /flota-mid/flota/alertas` | `200`. Alertas por batería baja, zona prohibida o ubicación desactualizada. `advertencias` puede indicar `zonas_no_verificadas`. | 200 |

#### Lecturas

```bash
# Estado de Flota MID
curl -sS -i "${FLOTA_MID_URL}/health"

# Recomendar vehículos
curl -sS -i "${FLOTA_MID_URL}/recomendaciones/vehiculo?lat=4.711&lng=-74.0721"

# Consultar alertas
curl -sS -i "${FLOTA_MID_URL}/flota/alertas"
```

### Viajes y Zonas CRUD

El listado y el detalle conservan `/viajes/viajes`. La verificación geográfica publicada usa `/viajes/zonas/verificar`. El alias `/viajes/viajes/zonas/verificar` que figura en el OpenAPI devolvió `404`. La paginación de este servicio empieza en `page=0`.

| Método y ruta pública | HTTP esperado y comprobación | Resultado en Azure |
| --- | --- | --- |
| `GET /viajes/health` | `200`. `status: "UP"` y `service: "viajes-zonas-crud"`. | 200 |
| `GET /viajes/ready` | `200`. `status: "READY"`; `503` si falla la base de datos. | 200 |
| `GET /viajes/viajes?page=0&size=1` | `200`. Lista paginada. Admite `usuarioId`, `vehiculoId`, `estado`, `desde`, `hasta` y `sort`. | 200 |
| `GET /viajes/viajes/{{VIAJE_LECTURA_ID}}` | `200`. Devuelve el viaje. Usa un `id` del listado. Un ID que no existe devuelve `404 viaje_no_encontrado`. | 200 en el E2E |
| `GET /viajes/zonas?page=0&size=2` | `200`. Lista paginada. Admite `tipo=parqueo`, `recargo` o `prohibida`. | 200 |
| `GET /viajes/zonas/zona-recargo-oriente` | `200`. Zona de recargo con polígono GeoJSON. | 200 |
| `GET /viajes/zonas/verificar?lat=4.711&lng=-74.0702` | `200`. `permitida: true` y una zona `recargo`. En `lat=4.711&lng=-74.07165`, `permitida: false` y una zona `prohibida`. | 200 |
| `POST /viajes/viajes` | `201`. Devuelve `id` y `estado: "iniciado"`. Usa esta operación en una prueba aislada del CRUD. | Por contrato |
| `PATCH /viajes/viajes/{{VIAJE_PRUEBA_ID}}` | `200`. Devuelve la observación. El mismo endpoint admite el modo de cierre del MID. | Por contrato |
| `POST /viajes/zonas` | `201`. Devuelve el `id` generado. El anillo debe terminar en el mismo punto en el que empieza. | Por contrato |
| `PUT /viajes/zonas/{{ZONA_PRUEBA_ID}}` | `200`. Devuelve la zona reemplazada. | Por contrato |
| `PATCH /viajes/zonas/{{ZONA_PRUEBA_ID}}` | `200`. Devuelve el nombre actualizado. Admite enviar solo los campos que cambian. | Por contrato |
| `DELETE /viajes/zonas/{{ZONA_PRUEBA_ID}}` | `204`. Sin cuerpo de respuesta. | Por contrato |

#### Lecturas

```bash
# Estado de Viajes CRUD
curl -sS -i "${VIAJES_CRUD_URL}/health"

# Disponibilidad de Viajes CRUD
curl -sS -i "${VIAJES_CRUD_URL}/ready"

# Listar viajes
curl -sS -i "${VIAJES_CRUD_URL}/viajes?page=0&size=1"

# Consultar viaje
curl -sS -i "${VIAJES_CRUD_URL}/viajes/${VIAJE_LECTURA_ID}"

# Listar zonas
curl -sS -i "${VIAJES_CRUD_URL}/zonas?page=0&size=2"

# Consultar zona
curl -sS -i "${VIAJES_CRUD_URL}/zonas/zona-recargo-oriente"

# Verificar zona de recargo
curl -sS -i "${VIAJES_CRUD_URL}/zonas/verificar?lat=4.711&lng=-74.0702"
```

#### Operaciones de escritura

```bash
# Crear viaje en CRUD
curl -sS -i -X POST "${VIAJES_CRUD_URL}/viajes" \
  -H 'Content-Type: application/json' \
  --data "{\"usuarioId\":\"${CEDULA_PRUEBA}\",\"vehiculoId\":\"${VEHICULO_PRUEBA}\",\"inicioEn\":\"${INICIO_EN}\",\"origen\":{\"type\":\"Point\",\"coordinates\":[-74.07345,4.711]}}"

# Actualizar observación del viaje
curl -sS -i -X PATCH "${VIAJES_CRUD_URL}/viajes/${VIAJE_PRUEBA_ID}" \
  -H 'Content-Type: application/json' \
  --data '{"observacion":"Prueba administrativa de APIM"}'

# Crear zona de prueba
curl -sS -i -X POST "${VIAJES_CRUD_URL}/zonas" \
  -H 'Content-Type: application/json' \
  --data '{"nombre":"Parqueo de prueba","tipo":"parqueo","poligono":{"type":"Polygon","coordinates":[[[-74.0735,4.7091],[-74.0732,4.7091],[-74.0732,4.7093],[-74.0735,4.7093],[-74.0735,4.7091]]]}}'

# Reemplazar zona de prueba
curl -sS -i -X PUT "${VIAJES_CRUD_URL}/zonas/${ZONA_PRUEBA_ID}" \
  -H 'Content-Type: application/json' \
  --data '{"nombre":"Parqueo de prueba actualizado","tipo":"parqueo","poligono":{"type":"Polygon","coordinates":[[[-74.0735,4.7091],[-74.0732,4.7091],[-74.0732,4.7093],[-74.0735,4.7093],[-74.0735,4.7091]]]}}'

# Actualizar zona de prueba
curl -sS -i -X PATCH "${VIAJES_CRUD_URL}/zonas/${ZONA_PRUEBA_ID}" \
  -H 'Content-Type: application/json' \
  --data '{"nombre":"Parqueo de prueba revisado"}'

# Eliminar zona de prueba
curl -sS -i -X DELETE "${VIAJES_CRUD_URL}/zonas/${ZONA_PRUEBA_ID}"
```

El `PATCH` de viaje también acepta este cuerpo de cierre del CRUD. El MID usa este modo al finalizar y coordina la liquidación y la liberación del vehículo.

```json
{
  "estado": "finalizado",
  "finEn": "2026-12-03T07:10:00Z",
  "destino": {
    "type": "Point",
    "coordinates": [
      -74.072,
      4.7092
    ]
  },
  "minutos": 10,
  "zonaDestinoId": "zona-parqueo-sur"
}
```

### Viajes MID

El prefijo público es `/viaje-mid` en singular. La ruta del backend agrega `/viajes`. El `404` de `/health` y `/ready` no impide usar las dos operaciones de viaje.

| Método y ruta pública | HTTP esperado y comprobación | Resultado en Azure |
| --- | --- | --- |
| `POST /viaje-mid/viajes/iniciar` | `201`. Guarda `viaje.id`. El viaje queda `iniciado` y el vehículo `en_viaje`. Puede devolver `409` por saldo, liquidación pendiente, batería o vehículo ocupado. | 201 en el E2E |
| `POST /viaje-mid/viajes/{{VIAJE_PRUEBA_ID}}/finalizar` | `200`. El viaje queda `finalizado`. Revisa `flota.actualizacion`, `liquidacion.estado` y `advertencias` para detectar pasos pendientes. | 200 en el E2E |

#### Operaciones de escritura

```bash
# Iniciar viaje
curl -sS -i -X POST "${VIAJES_MID_URL}/viajes/iniciar" \
  -H 'Content-Type: application/json' \
  --data "{\"usuarioId\":\"${CEDULA_PRUEBA}\",\"vehiculoId\":\"${VEHICULO_PRUEBA}\"}"

# Finalizar viaje
curl -sS -i -X POST "${VIAJES_MID_URL}/viajes/${VIAJE_PRUEBA_ID}/finalizar" \
  -H 'Content-Type: application/json' \
  --data '{"lat":4.7092,"lng":-74.072}'
```

### Cuentas CRUD

Las cédulas se envían como cadenas de dígitos. La paginación usa `pagina=1` y `tamano`. `DELETE` desactiva al usuario y conserva su historial.

| Método y ruta pública | HTTP esperado y comprobación | Resultado en Azure |
| --- | --- | --- |
| `GET /cuentas/health` | `200`. `estado: "ok"` y `servicio: "cuentas-crud"`. | 200 |
| `GET /cuentas/usuarios?estado=activo&pagina=1&tamano=1` | `200`. Resultado paginado en `datos[]`. Admite `correo` como filtro. | 200 |
| `GET /cuentas/usuarios/{{CEDULA_LECTURA}}` | `200`. Cédula, nombre, correo y estado. | 200 |
| `GET /cuentas/usuarios/{{CEDULA_LECTURA}}/billetera` | `200`. Saldo disponible en COP y `liquidacion_pendiente`. | 200 |
| `GET /cuentas/usuarios/{{CEDULA_LECTURA}}/movimientos?pagina=1&tamano=2` | `200`. Historial paginado en `datos[]`. El parámetro `tipo` admite `recarga` o `debito`. | 200 |
| `GET /cuentas/usuarios/{{CEDULA_LECTURA}}/liquidaciones` | `200`. Array de liquidaciones. Puede estar vacío. | 200 |
| `POST /cuentas/usuarios` | `201`. Usuario `activo` con saldo inicial cero. | 201 en el E2E |
| `PUT /cuentas/usuarios/{{CEDULA_PRUEBA}}` | `200`. Devuelve nombre y correo actualizados. | Por contrato |
| `PATCH /cuentas/usuarios/{{CEDULA_PRUEBA}}` | `200`. Devuelve `estado`. También acepta `inactivo`. | Por contrato |
| `DELETE /cuentas/usuarios/{{CEDULA_PRUEBA}}` | `204`. Borrado lógico, sin cuerpo de respuesta. | 204 en el E2E |
| `POST /cuentas/usuarios/{{CEDULA_PRUEBA}}/movimientos` | `201` / `200`. `201` al registrar la referencia y `200` al devolver el movimiento ya registrado. `tipo` también admite `debito`. Modifica el saldo. | 201 en el E2E |
| `POST /cuentas/liquidaciones` | `201`. Devuelve el UUID de la liquidación y `estado: "pendiente"`. Usa un viaje de prueba. | Por contrato |
| `PATCH /cuentas/liquidaciones/{{LIQUIDACION_PRUEBA_ID}}` | `200`. Usa el UUID de la liquidación. Este cambio de estado por sí solo no registra un débito. | Por contrato |

#### Lecturas

```bash
# Estado de Cuentas CRUD
curl -sS -i "${CUENTAS_CRUD_URL}/health"

# Listar usuarios
curl -sS -i "${CUENTAS_CRUD_URL}/usuarios?estado=activo&pagina=1&tamano=1"

# Consultar usuario
curl -sS -i "${CUENTAS_CRUD_URL}/usuarios/${CEDULA_LECTURA}"

# Consultar billetera
curl -sS -i "${CUENTAS_CRUD_URL}/usuarios/${CEDULA_LECTURA}/billetera"

# Listar movimientos
curl -sS -i "${CUENTAS_CRUD_URL}/usuarios/${CEDULA_LECTURA}/movimientos?pagina=1&tamano=2"

# Listar liquidaciones
curl -sS -i "${CUENTAS_CRUD_URL}/usuarios/${CEDULA_LECTURA}/liquidaciones"
```

#### Operaciones de escritura

```bash
# Crear usuario
curl -sS -i -X POST "${CUENTAS_CRUD_URL}/usuarios" \
  -H 'Content-Type: application/json' \
  --data "{\"cedula\":\"${CEDULA_PRUEBA}\",\"primerNombre\":\"Usuario\",\"primerApellido\":\"Prueba\",\"correo\":\"${CORREO_PRUEBA}\"}"

# Actualizar datos del usuario
curl -sS -i -X PUT "${CUENTAS_CRUD_URL}/usuarios/${CEDULA_PRUEBA}" \
  -H 'Content-Type: application/json' \
  --data "{\"primerNombre\":\"Persona\",\"primerApellido\":\"Prueba\",\"correo\":\"${CORREO_PRUEBA}\"}"

# Cambiar estado del usuario
curl -sS -i -X PATCH "${CUENTAS_CRUD_URL}/usuarios/${CEDULA_PRUEBA}" \
  -H 'Content-Type: application/json' \
  --data '{"estado":"activo"}'

# Desactivar usuario
curl -sS -i -X DELETE "${CUENTAS_CRUD_URL}/usuarios/${CEDULA_PRUEBA}"

# Registrar movimiento
curl -sS -i -X POST "${CUENTAS_CRUD_URL}/usuarios/${CEDULA_PRUEBA}/movimientos" \
  -H 'Content-Type: application/json' \
  --data "{\"tipo\":\"recarga\",\"monto\":20000,\"referencia\":\"${REFERENCIA_PRUEBA}\",\"descripcion\":\"Recarga de prueba sin Stripe\"}"

# Crear liquidación pendiente
curl -sS -i -X POST "${CUENTAS_CRUD_URL}/liquidaciones" \
  -H 'Content-Type: application/json' \
  --data "{\"cedula\":\"${CEDULA_PRUEBA}\",\"referencia\":\"${VIAJE_PRUEBA_ID}\"}"

# Cambiar estado de la liquidación
curl -sS -i -X PATCH "${CUENTAS_CRUD_URL}/liquidaciones/${LIQUIDACION_PRUEBA_ID}" \
  -H 'Content-Type: application/json' \
  --data '{"estado":"realizada"}'
```

### Cuentas MID

El MID calcula cobros de viajes y abre sesiones de recarga. Para recargas por Stripe, el crédito se registra tras un webhook válido de checkout completado.

| Método y ruta pública | HTTP esperado y comprobación | Resultado en Azure |
| --- | --- | --- |
| `GET /liquidacion/usuarios/{{CEDULA_LECTURA}}/resumen-gasto?mes={{MES}}` | `200`. Resumen para `mes=AAAA-MM`. Con un mes sin viajes se observó `cantidadViajes: 0` y `gastoTotal: 0`. | 200 |
| `POST /liquidacion/liquidaciones` | `200`. Devuelve el desglose y modifica la billetera. El flujo E2E ya realiza esta operación al finalizar. | 200 mediante Viajes MID |
| `POST /liquidacion/recargar-saldo/{{CEDULA_PRUEBA}}` | `200`. Devuelve la URL de checkout. Para probar el pago, usa el modo de prueba de Stripe. | Por contrato |
| `POST /liquidacion/webhook-stripe` | `200`. Con un evento `checkout.session.completed` firmado devuelve el movimiento; otros eventos válidos pueden devolver `200` sin cuerpo. | Por contrato |

#### Lecturas

```bash
# Consultar resumen mensual
curl -sS -i "${CUENTAS_MID_URL}/usuarios/${CEDULA_LECTURA}/resumen-gasto?mes=${MES}"
```

#### Operaciones de escritura

```bash
# Liquidar viaje finalizado
curl -sS -i -X POST "${CUENTAS_MID_URL}/liquidaciones" \
  -H 'Content-Type: application/json' \
  --data "{\"viajeId\":\"${VIAJE_PRUEBA_ID}\"}"

# Abrir sesión de recarga
curl -sS -i -X POST "${CUENTAS_MID_URL}/recargar-saldo/${CEDULA_PRUEBA}" \
  -H 'Content-Type: application/json' \
  --data '{"valor":20000}'

# Recibir webhook de Stripe
curl -sS -i -X POST "${CUENTAS_MID_URL}/webhook-stripe" \
  -H "Stripe-Signature: ${STRIPE_SIGNATURE}" \
  -H 'Content-Type: application/json' \
  --data-binary @evento-stripe.json
```

Para el webhook, guarda el JSON crudo que firmó Stripe en `evento-stripe.json` y pon su cabecera `Stripe-Signature` en `STRIPE_SIGNATURE`. En Postman, asigna el mismo JSON crudo a `STRIPE_PAYLOAD`. Este ejemplo muestra los campos que procesa el backend.

```json
{
  "id": "evt_ejemplo",
  "object": "event",
  "type": "checkout.session.completed",
  "data": {
    "object": {
      "id": "cs_test_ejemplo",
      "object": "checkout.session",
      "metadata": {
        "cedula": "900000000000012345",
        "monto": "20000"
      }
    }
  }
}
```

### Salud de los servicios y tokens opcionales

| Método y ruta pública | HTTP esperado y comprobación | Resultado en Azure |
| --- | --- | --- |
| `GET /viaje-mid/health` | `200`. El backend responde `status: "UP"` cuando se publica la operación. | 404 de APIM |
| `GET /viaje-mid/ready` | `200`. El backend informa `status: "READY"` y configuración de dependencias. | 404 de APIM |
| `GET /liquidacion/health` | `200`. El backend responde `status: "UP"` cuando se publica la operación. | 404 de APIM |
| `POST /token` | `200`. Si se habilita, devuelve el token para `Authorization: Bearer …`. | Fuera del flujo actual |

```bash
# Estado de Viajes MID
curl -sS -i "${VIAJES_MID_URL}/health"

# Disponibilidad de Viajes MID
curl -sS -i "${VIAJES_MID_URL}/ready"

# Estado de Cuentas MID
curl -sS -i "${CUENTAS_MID_URL}/health"

# Obtener token OAuth2
curl -sS -i -X POST "${TOKENS_URL}" \
  --data-urlencode "grant_type=client_credentials" \
  --data-urlencode "client_id=${CLIENT_ID}" \
  --data-urlencode "client_secret=${CLIENT_SECRET}"
```

Para `/token`, en Postman usa **Body → x-www-form-urlencoded** y define `CLIENT_ID` y `CLIENT_SECRET` como valores locales. Si el cliente necesita un subconjunto de permisos, agrega `scope` con los alcances separados por espacios.

## Flujo E2E

El flujo crea un usuario y un vehículo exclusivos de prueba, carga saldo mediante Cuentas CRUD y termina el viaje en Parqueo Sur. La recarga del flujo se registra en el CRUD como saldo de prueba y no usa Stripe. El viaje y los movimientos quedan en el historial aunque se desactive el usuario.

En Postman, ejecuta **E2E · viaje y saldo de prueba** con **Run folder**. Activa **Keep variable values** si quieres conservar los identificadores después de la corrida. La carpeta genera identificadores únicos, guarda `viaje.id`, calcula el mes en hora de Bogotá y retira los recursos de prueba al final. Si falla una validación, la ejecución se detiene. Consulta el estado del viaje con `E2E_VIAJE` antes de repetir el flujo. Si sigue `iniciado`, resuélvelo antes de intentar eliminar el vehículo. [Documentación de Postman sobre el orden de ejecución](https://learning.postman.com/docs/tests-and-scripts/running-collections/building-workflows)

Para repetirlo con `curl`, pega este bloque en la misma terminal después de definir las URLs. Requiere Python 3 para leer y comparar el JSON. Si en tu terminal el comando es `python3`, ejecuta antes `PYTHON=python3`.

```bash
(
  set -euo pipefail
  PYTHON="${PYTHON:-python}"
  RUN_ID=$("$PYTHON" -c 'import uuid; print(uuid.uuid4().int % 10**17)')
  CEDULA="99${RUN_ID}"
  VEHICULO="veh-apim-${RUN_ID}"
  MES=$(TZ=America/Bogota date +%Y-%m)
  TMP_APIM=$(mktemp -d)
  trap 'rm -f "$TMP_APIM"/*.json; rmdir "$TMP_APIM"' EXIT

  api() {
    local archivo=$1 esperado=$2 metodo=$3 url=$4 estado
    shift 4
    estado=$(curl -sS --max-time 90 -o "$TMP_APIM/$archivo.json" -w '%{http_code}' \
      -X "$metodo" "$url" "$@") || return 1
    printf '%s %s → %s\n' "$metodo" "$url" "$estado"
    if [[ "$estado" != "$esperado" ]]; then
      cat "$TMP_APIM/$archivo.json" >&2
      printf '\nSe esperaba HTTP %s\n' "$esperado" >&2
      return 1
    fi
  }

  guardar_json() {
    api "$1" "$2" POST "$3" -H 'Content-Type: application/json' --data "$4"
  }

  printf 'Recursos de prueba: usuario %s, vehículo %s\n' "$CEDULA" "$VEHICULO"
  api zona 200 GET "$VIAJES_CRUD_URL/zonas/verificar?lat=4.7092&lng=-74.072"
  "$PYTHON" -c 'import json,sys; z=json.load(open(sys.argv[1])); assert z["permitida"] and any(i["tipo"] == "parqueo" for i in z["zonas"])' "$TMP_APIM/zona.json"
  guardar_json usuario 201 "$CUENTAS_CRUD_URL/usuarios" \
    "{\"cedula\":\"$CEDULA\",\"primerNombre\":\"Usuario\",\"primerApellido\":\"Prueba\",\"correo\":\"apim-${RUN_ID}@example.com\"}"
  guardar_json vehiculo 201 "$FLOTA_CRUD_URL/vehiculos" \
    "{\"id\":\"$VEHICULO\",\"tipo\":\"bicicleta\",\"bateriaPct\":85,\"estado\":\"disponible\",\"ubicacion\":{\"type\":\"Point\",\"coordinates\":[-74.07345,4.711]}}"
  guardar_json recarga 201 "$CUENTAS_CRUD_URL/usuarios/$CEDULA/movimientos" \
    "{\"tipo\":\"recarga\",\"monto\":20000,\"referencia\":\"apim-${RUN_ID}\"}"
  api saldo_inicial 200 GET "$CUENTAS_CRUD_URL/usuarios/$CEDULA/billetera"

  guardar_json inicio 201 "$VIAJES_MID_URL/viajes/iniciar" \
    "{\"usuarioId\":\"$CEDULA\",\"vehiculoId\":\"$VEHICULO\"}"
  VIAJE_ID=$("$PYTHON" -c 'import json,sys; print(json.load(open(sys.argv[1]))["viaje"]["id"])' "$TMP_APIM/inicio.json")
  printf 'Viaje de prueba: %s\n' "$VIAJE_ID"
  api ocupado 200 GET "$FLOTA_CRUD_URL/vehiculos/$VEHICULO"
  guardar_json cierre 200 "$VIAJES_MID_URL/viajes/$VIAJE_ID/finalizar" '{"lat":4.7092,"lng":-74.072}'
  api viaje 200 GET "$VIAJES_CRUD_URL/viajes/$VIAJE_ID"
  api libre 200 GET "$FLOTA_CRUD_URL/vehiculos/$VEHICULO"
  api saldo_final 200 GET "$CUENTAS_CRUD_URL/usuarios/$CEDULA/billetera"
  api debitos 200 GET "$CUENTAS_CRUD_URL/usuarios/$CEDULA/movimientos?tipo=debito"
  api resumen 200 GET "$CUENTAS_MID_URL/usuarios/$CEDULA/resumen-gasto?mes=$MES"

  "$PYTHON" - "$TMP_APIM" "$VIAJE_ID" <<'PY'
from decimal import Decimal
import json
from pathlib import Path
import sys

carpeta, viaje_id = Path(sys.argv[1]), int(sys.argv[2])

def respuesta(nombre):
    return json.loads((carpeta / f"{nombre}.json").read_text(encoding="utf-8"), parse_float=Decimal)

inicio = respuesta("inicio")
assert inicio["viaje"]["estado"] == "iniciado"
assert inicio["vehiculo"]["estado"] == respuesta("ocupado")["estado"] == "en_viaje"
cierre, viaje, libre = (respuesta(nombre) for nombre in ("cierre", "viaje", "libre"))
assert cierre["viaje"]["estado"] == viaje["estado"] == "finalizado" and viaje["id"] == viaje_id
assert not cierre["multa"] and viaje["zonaDestinoId"] == "zona-parqueo-sur"
assert cierre["flota"]["actualizacion"] == "confirmada" and libre["estado"] == "disponible"
assert libre["ubicacion"]["coordinates"] == viaje["destino"]["coordinates"] == [Decimal("-74.072"), Decimal("4.7092")]
assert cierre["liquidacion"]["estado"] == "liquidada", cierre["liquidacion"]
total = cierre["liquidacion"]["desglose"]["total"]
antes, despues = respuesta("saldo_inicial"), respuesta("saldo_final")
assert antes["saldo"] == 20000 and antes["moneda"] == despues["moneda"] == "COP"
assert total > 0 and antes["saldo"] - despues["saldo"] == total and not despues["liquidacion_pendiente"]
assert cierre["liquidacion"]["desglose"]["saldoRestante"] == despues["saldo"]
assert any(i["tipo"] == "debito" and i["monto"] == total for i in respuesta("debitos")["datos"])
resumen = respuesta("resumen")
assert resumen["cantidadViajes"] == 1 and resumen["gastoTotal"] == total
print(f"Viaje {viaje_id} verificado. Débito: {total} COP. Saldo final: {despues['saldo']} COP.")
PY

  api eliminar_vehiculo 204 DELETE "$FLOTA_CRUD_URL/vehiculos/$VEHICULO"
  api desactivar_usuario 204 DELETE "$CUENTAS_CRUD_URL/usuarios/$CEDULA"
)
```

El monto depende de la duración y de las reglas de liquidación. Comprueba la diferencia de saldos y el débito. En la corrida del 3 de diciembre, el viaje duró 0 minutos y `POST /viaje-mid/viajes/8/finalizar` devolvió este desglose en `liquidacion.desglose`.

```json
{
  "viajeId": "8",
  "tarifaBase": 1000,
  "recargo": 0,
  "descuento": 500,
  "total": 500,
  "saldoRestante": 19500
}
```

## Interpretar las respuestas

| Respuesta | Qué indica |
| --- | --- |
| `200`, `201`, `204` | Consulta, actualización o creación exitosa según la operación. `204` se entrega sin cuerpo. |
| `400 solicitud_invalida` | Método y ruta llegaron al servicio, que rechazó los campos o parámetros. APIM respondió así en ambos `POST` de Viajes MID cuando se envió `{}`. |
| `404` con `statusCode` y `message: "Resource not found"` | APIM no reconoció la combinación de método y ruta. Así respondieron `/viaje-mid/health`, `/viaje-mid/ready` y `/liquidacion/health`. |
| `404` con `codigo: "viaje_no_encontrado"` u otro error de dominio | El servicio recibió la petición y no encontró el recurso. El listado permite obtener un ID existente. |
| `409` con `codigo` y `mensaje` | La operación choca con el estado actual. Ejemplos `vehiculo_no_disponible`, `saldo_insuficiente` y `viaje_no_finalizable`. |
| `503 servicio_externo_no_disponible` | El servicio de clima o direcciones no pudo consultar al proveedor. Durante la verificación, clima devolvió este error y direcciones respondió `200`. |

### Contratos consultados

En el workspace de Rodar, los contratos están en `ApiFlota/docs/openapi-3.0.3.json`, `ApiFlotaMID/docs/openapi-3.0.3.json`, `Viaje-y-Zonas/docs/openapi-crud.yaml`, `Viaje-y-Zonas/docs/openapi-mid.yaml`, `Rodar-Cuentas/API-CRUD/cuentas-crud.openapi.yaml` y `Rodar-Cuentas/mid-liquidacion/openapi.yaml`. El catálogo usa los prefijos y las variantes de ruta que se comprobaron en Azure.
