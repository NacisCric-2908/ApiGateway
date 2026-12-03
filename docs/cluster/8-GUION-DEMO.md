# 8. Guion de la demostración (los 11 pasos del X1 §9)

**Requisitos:** los PR de Cuentas (#28) y Viajes (#47) fusionados y desplegados, y `/viajes-mid` publicado por Jan ([9-QUE-SE-ARREGLO-Y-QUE-FALTA.md](9-QUE-SE-ARREGLO-Y-QUE-FALTA.md)).
**30 minutos antes**, ponga los seis Container Apps con `--min-replicas 1` para que no haya arranques en frío ([4-DESPLEGAR-EN-AZURE.md](4-DESPLEGAR-EN-AZURE.md) §4.2).

**Con Postman (lo más fácil):** carpeta **4. Demostración** de la [colección](rodar-cluster.postman_collection.json). Cada petición guarda sola el vehículo y el viaje para la siguiente, y la pestaña *Test Results* dice si salió lo esperado. Para el paso 10 hay que apagar `flota-crud` en el portal.

**Con la terminal:** los mismos pasos, abajo.

```bash
G=https://rodar-api-gateway.azure-api.net
J='Content-Type: application/json'
ver() { python3 -m json.tool; }      # formatea la respuesta
```

**Datos de la semilla** (coinciden con lo que está desplegado):

| Qué | Valor |
|---|---|
| Usuario con saldo, sin viajes previos | `1000000003` (20 000 COP). De repuesto: `1000000005`, `1000000008`, `1000000010` |
| Usuario sin saldo | `1000000001` (0 COP) |
| Punto con vehículos cerca | `lat=4.711`, `lng=-74.0721` (Suba) |
| Zona de recargo (`zona-recargo-oriente`) | centro `lat=4.711`, `lng=-74.0702` |
| Zona prohibida (`zona-prohibida-centro`) | centro `lat=4.711`, `lng=-74.07165` |

> Cada ensayo **cambia datos reales**: mueve el vehículo, cobra al usuario y gasta su descuento de primer viaje. Para el siguiente ensayo use otro usuario y otro vehículo.

## Pasos

**1 y 2. Token sin credenciales (401) y token del MID Flota sin alcance (403).** Solo se pueden mostrar si Jan activó la validación de tokens ([7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) §5):

```bash
curl -s -o /dev/null -w "%{http_code}\n" -X POST "$G/token" -d grant_type=client_credentials -d client_id=x -d client_secret=y   # 401
T=$(curl -s -X POST "$G/token" -d grant_type=client_credentials -d client_id=mid-flota -d client_secret=<secreto> | python3 -c "import sys,json;print(json.load(sys.stdin)['access_token'])")
curl -s -o /dev/null -w "%{http_code}\n" -X POST "$G/viajes-mid/viajes/iniciar" -H "Authorization: Bearer $T" -H "$J" -d '{"usuarioId":"1000000003","vehiculoId":"veh-0014"}'   # 403
```

Si no está activa (hoy no lo está), dígalo con honestidad y muestre que está implementada en el repo `ApiGateway` (KrakenD + servicio de tokens): `make up` y `make test` en local, pruebas `pruebas/tests/test_seguridad.py` (matriz de 401 y 403).

**3. Recomendación cerca de un punto sembrado** → 200, de 1 a 3 vehículos, ninguno con batería menor a 25 %:

```bash
curl -s "$G/flota-mid/recomendaciones/vehiculo?lat=4.711&lng=-74.0721" | ver
```

Anote un `vehiculoId` de la respuesta (abajo se llama `VEH`). Qué decir: "son máximo 3, a 500 m o menos, con batería de al menos 25 % y fuera de la zona prohibida; `veh-0016` es el más cercano pero no sale porque está en la zona prohibida".

**4. Iniciar viaje con un usuario con saldo** → 201, y el vehículo pasa a `en_viaje`:

```bash
VEH=veh-0014    # el del paso 3
curl -s -X POST "$G/viajes-mid/viajes/iniciar" -H "$J" -d "{\"usuarioId\":\"1000000003\",\"vehiculoId\":\"$VEH\"}" | ver
curl -s "$G/flota/vehiculos/$VEH" | ver          # "estado": "en_viaje"
```

Anote `viaje.id` (abajo se llama `VIAJE`).

**5. Iniciar otra vez con el mismo vehículo** → 409 `vehiculo_no_disponible`:

```bash
curl -s -w "\n%{http_code}\n" -X POST "$G/viajes-mid/viajes/iniciar" -H "$J" -d "{\"usuarioId\":\"1000000008\",\"vehiculoId\":\"$VEH\"}"
```

**6. Iniciar con un usuario sin saldo** → 409 `saldo_insuficiente`, y el vehículo sigue disponible:

```bash
curl -s -w "\n%{http_code}\n" -X POST "$G/viajes-mid/viajes/iniciar" -H "$J" -d '{"usuarioId":"1000000001","vehiculoId":"veh-0022"}'
```

**7. Finalizar en la zona de recargo** → 200, con la liquidación y su recargo del 20 %:

```bash
VIAJE=<id del paso 4>
curl -s -X POST "$G/viajes-mid/viajes/$VIAJE/finalizar" -H "$J" -d '{"lat":4.711,"lng":-74.0702}' | ver
```

Qué mostrar en la respuesta:
- `minutos`;
- `liquidacion.estado = liquidada`;
- `liquidacion.desglose` con `tarifaBase`, `recargo` (20 %), `descuento` (50 % por primer viaje), `total` y `saldoRestante`;
- `direccionDestino` (Nominatim, el API de tercero de Viajes);
- `flota.actualizacion = confirmada`.

Cuenta: `tarifaBase = 1000 + 350 × minutos`; `total = tarifaBase + 20 % − 50 %`.

**8. Repetir el paso 7** → 409 `viaje_no_finalizable`:

```bash
curl -s -w "\n%{http_code}\n" -X POST "$G/viajes-mid/viajes/$VIAJE/finalizar" -H "$J" -d '{"lat":4.711,"lng":-74.0702}'
```

**9. Resumen de gasto del mes** → 200, y `gastoTotal` coincide con el `total` del paso 7:

```bash
curl -s "$G/liquidacion/usuarios/1000000003/resumen-gasto?mes=2026-12" | ver
```

**10. Apagar Flota y repetir el paso 3** → 503:

Portal → Container App `flota-crud` → **Stop**. Luego:

```bash
curl -s -w "\n%{http_code}\n" "$G/flota-mid/recomendaciones/vehiculo?lat=4.711&lng=-74.0721"
```

Después: Portal → `flota-crud` → **Start**.

**11. Viaje inexistente a través de Cuentas** → 404 `viaje_no_encontrado`:

```bash
curl -s -w "\n%{http_code}\n" -X POST "$G/liquidacion/liquidaciones" -H "$J" -d '{"viajeId":"999999"}'
```

## Extras que suman (si sobra tiempo)

```bash
curl -s "$G/flota-mid/flota/alertas" | ver                                   # alertas: batería, zona prohibida, sin actualizar
curl -s "$G/viajes/zonas/verificar?lat=4.711&lng=-74.07165" | ver           # permitida: false (zona prohibida)
curl -s "$G/flota/localidades/verificar?lat=4.711&lng=-74.0721" | ver       # Suba, dentro de Bogotá
curl -s "$G/flota/vehiculos/veh-0001/clima" | ver                            # Open-Meteo (API de tercero de Flota)
```

## Si algo falla en vivo

| Respuesta | Qué significa | Qué hacer |
|---|---|---|
| Tarda 10 a 25 s y luego responde | Arranque en frío | Normal con réplicas en 0; suba a 1 antes de la demo |
| `404 Resource not found` (formato del APIM) | La ruta u operación no está publicada en el APIM | [7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) §2 y §3 |
| `401` con `no_autorizado` | El `X-Gateway-Secret` del APIM no coincide con el del servicio | [7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) §4 |
| `409 liquidacion_pendiente` al iniciar | El usuario tiene un cobro pendiente (le faltó saldo) | Use otro usuario |
| `liquidacion.estado = pendiente` al finalizar | El MID de Cuentas no respondió o no hay saldo | Se ve en `advertencias`; es el comportamiento pedido (V-HU6) |
