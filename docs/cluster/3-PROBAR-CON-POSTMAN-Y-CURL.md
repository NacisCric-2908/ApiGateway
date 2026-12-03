# 3. Probar las APIs con Postman y con curl

Aquí se explica **cada llamada**: qué método usar, a qué URL, qué cuerpo (JSON) mandar y qué respuesta debe salir.

> Las respuestas marcadas **(real)** se copiaron de lo que devolvió Azure el 2 de diciembre de 2026. Las marcadas **(ejemplo)** son llamadas que cambian datos: no se corrieron contra Azure, y los números (id del viaje, minutos) cambian cada vez; lo que no cambia es la **forma** de la respuesta.

## 3.1 Antes de empezar

1. **Las carpetas 0 a 3 son solo lecturas** (`GET`). Se pueden repetir sin miedo: no cambian nada.
2. **La carpeta 4 cambia datos reales**: aparta vehículos y **cobra plata**. Úsela solo para ensayar la demo, y cada vez con otro usuario y otro vehículo.
3. **No hace falta token ni contraseña.** El gateway pone solo el secreto que necesitan los servicios.

## 3.2 Postman desde cero

### Instalar e importar la colección

1. Instale Postman (<https://www.postman.com/downloads/>) o use la versión web.
2. Botón **Import** (arriba a la izquierda) → arrastre [rodar-cluster.postman_collection.json](rodar-cluster.postman_collection.json) → **Import**.
   - Si no tiene el archivo: ábralo en GitHub, botón **Raw**, copie la dirección y en Postman use **Import → Link**.
3. A la izquierda aparece **"Rodar · clúster completo (Azure)"** con 5 carpetas. Abra una petición y presione **Send**.

### Las 5 partes de una petición (la pantalla de Postman)

```
┌────────┬──────────────────────────────────────────────────┬──────┐
│ GET  ▼ │ {{gateway}}/flota/vehiculos/veh-0014             │ Send │   ← (1) método  (2) URL
├────────┴──────────────────────────────────────────────────┴──────┤
│ Params | Authorization | Headers | Body | Scripts | Tests        │   ← pestañas
├───────────────────────────────────────────────────────────────────┤
│ (3) Params: lat, lng…   (4) Body: el JSON que se envía            │
├───────────────────────────────────────────────────────────────────┤
│ (5) Abajo: Body = respuesta · Status = 200 OK · Time · Tests      │
└───────────────────────────────────────────────────────────────────┘
```

| Parte | Qué es | Cómo se llena |
|---|---|---|
| **(1) Método** | El verbo: `GET` leer, `POST` crear, `PATCH` cambiar | Lista desplegable a la izquierda de la URL |
| **(2) URL** | A dónde va la petición | Se escribe: `{{gateway}}/flota/vehiculos/veh-0014`. `{{gateway}}` es una variable que Postman cambia por `https://rodar-api-gateway.azure-api.net` |
| **(3) Params** | Lo que va después del `?` en la URL (`lat=4.711&lng=-74.0721`) | Pestaña **Params**: una fila por parámetro (Key `lat`, Value `4.711`). Postman arma la URL solo. También puede escribirlos directo en la URL |
| **(4) Body** | El JSON que se envía (solo en `POST` y `PATCH`) | Pestaña **Body** → marque **raw** → a la derecha cambie `Text` por **JSON** → pegue el JSON |
| **Headers** | Datos extra de la petición | Con **raw + JSON**, Postman agrega solo `Content-Type: application/json`. No hay que agregar nada más |
| **(5) Respuesta** | Lo que devuelve la API | Abajo: **Body** (el JSON), **Status** (`200 OK`), **Time**, y la pestaña **Test Results** (verde = salió lo esperado) |

### Receta: hacer una petición `GET` a mano (sin la colección)

1. Botón **+** (nueva pestaña). Método: **GET**.
2. URL: `https://rodar-api-gateway.azure-api.net/flota/vehiculos/veh-0014`.
3. **Send**. Debe salir `200 OK` y el JSON del vehículo.

### Receta: hacer una petición `POST` a mano

1. Nueva pestaña. Método: **POST**.
2. URL: `https://rodar-api-gateway.azure-api.net/viajes-mid/viajes/iniciar`.
3. Pestaña **Body** → **raw** → **JSON** → pegue:
   ```json
   {
     "usuarioId": "1000000003",
     "vehiculoId": "veh-0014"
   }
   ```
4. **Send**. Debe salir `201 Created`.

### Variables de la colección

Clic en la colección → pestaña **Variables**. Si cambia el valor de `gateway`, cambia en todas las peticiones.

| Variable | Valor inicial | Qué es |
|---|---|---|
| `gateway` | `https://rodar-api-gateway.azure-api.net` | La dirección del gateway |
| `usuario` | `1000000003` | Usuario con saldo (20 000 COP) |
| `usuarioOtro` | `1000000008` | Otro usuario con saldo (para el paso 5) |
| `usuarioSinSaldo` | `1000000001` | Usuario con 0 COP |
| `vehiculo` | `veh-0014` | Se reemplaza solo en el paso 3 de la demo |
| `vehiculoOtro` | `veh-0022` | Para el paso 6 |
| `viaje` | `1` | Se reemplaza solo en el paso 4 de la demo |
| `lat`, `lng` | `4.711`, `-74.0721` | Un punto de Suba con vehículos cerca |
| `mes` | `2026-12` | Se calcula solo con la fecha de hoy |

### Correr una carpeta entera

Clic derecho en la carpeta → **Run folder** → **Run**. Postman ejecuta todas las peticiones en orden y muestra cuáles pasaron.

### Lo que hoy da rojo (y es normal)

| Petición | Por qué | Se arregla cuando |
|---|---|---|
| `MID Viajes /health` y toda la carpeta 4 | `/viajes-mid` no está publicado en el gateway | Jan lo publique ([7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md)) |
| `MID: resumen de gasto del mes` | El MID de Cuentas responde 500 | Cuentas fusione y despliegue su PR #28 |
| `Clima donde está el vehículo` | El tercero (Open-Meteo) a veces no responde: da 503 `servicio_externo_no_disponible` | Se reintenta más tarde; es el comportamiento diseñado |

## 3.3 curl desde cero

`curl` es un comando de la terminal (en Windows: **Git Bash** o **WSL**). Parte por parte:

```bash
curl -s -X POST "$G/viajes-mid/viajes/iniciar" -H "Content-Type: application/json" -d '{"usuarioId":"1000000003","vehiculoId":"veh-0014"}'
#    │  │       └── la URL                      └── una cabecera                    └── el cuerpo JSON
#    │  └── -X: el método (sin -X es GET)
#    └── -s: no mostrar la barra de progreso
```

| Opción | Para qué |
|---|---|
| `-X POST` | El método. Sin `-X` es `GET` |
| `-H "Content-Type: application/json"` | Avisa que el cuerpo es JSON (obligatorio con `-d`) |
| `-d '{...}'` | El cuerpo. Va entre comillas simples |
| `-s` | Silencioso (sin barra de progreso) |
| `-w "\n%{http_code}\n"` | Al final imprime el **código de estado** (200, 404…) |
| `\| python3 -m json.tool` | Muestra el JSON ordenado y legible |

Defina la dirección una sola vez por terminal:

```bash
G=https://rodar-api-gateway.azure-api.net
```

> En la URL de un `GET` con `&`, ponga **siempre comillas** (`"$G/flota/vehiculos?lat=4.711&lng=-74.0721"`); sin ellas la terminal corta en el `&`.

## 3.4 Catálogo de llamadas (método, URL, cuerpo, resultado)

En cada una: **Postman** = método y URL a escribir; **curl** = el comando; **Cuerpo** = el JSON (solo `POST`/`PATCH`); **Resultado** = lo que debe salir.

### A. ¿Está vivo cada servicio?

Todas son `GET`, sin cuerpo.

| Servicio | URL | Resultado (real) |
|---|---|---|
| CRUD Flota | `{{gateway}}/flota/health` | `200` `{"estado":"ok"}` |
| MID Flota | `{{gateway}}/flota-mid/health` | `200` `{"estado":"ok"}` |
| CRUD Viajes | `{{gateway}}/viajes/health` | `200` `{"status":"UP","service":"viajes-zonas-crud",...}` |
| CRUD Cuentas | `{{gateway}}/cuentas/health` | `200` `{"estado":"ok","servicio":"cuentas-crud"}` |
| MID Viajes | `{{gateway}}/viajes-mid/health` | hoy `404` `{"statusCode":404,"message":"Resource not found"}` (falta publicarlo) |

```bash
curl "$G/flota/health"
```

Si tarda 10 a 25 s, el servicio estaba dormido (arranque en frío): es normal.

---

### B. Flota

#### B1. Ver un vehículo

- **Postman:** método **GET** · URL `{{gateway}}/flota/vehiculos/veh-0014` · sin cuerpo.
- **curl:** `curl "$G/flota/vehiculos/veh-0014"`
- **Resultado (real) `200`:**
  ```json
  {
    "tipo": "bicicleta",
    "bateriaPct": 81,
    "estado": "disponible",
    "ubicacion": { "type": "Point", "coordinates": [-74.07345, 4.711] },
    "id": "veh-0014",
    "localidad": { "codigo": "11", "nombre": "Suba" },
    "actualizadoEn": "2026-11-29T03:50:33.437000Z"
  }
  ```
- **Cómo leerlo:** `estado` es `disponible`, `en_viaje` o `mantenimiento`. `ubicacion.coordinates` es `[longitud, latitud]` (¡al revés que en la URL!).
- **Si el id no existe (real) `404`:** `{"codigo":"vehiculo_no_encontrado","mensaje":"No existe el vehículo 'veh-XXXX'.","detalle":{}}`

#### B2. Buscar vehículos cerca de un punto

- **Postman:** **GET** · URL `{{gateway}}/flota/vehiculos` · pestaña **Params**:

  | Key | Value | Qué hace |
  |---|---|---|
  | `lat` | `4.711` | Latitud del punto |
  | `lng` | `-74.0721` | Longitud del punto (van juntas `lat` y `lng`) |
  | `radioMetros` | `150` | Radio de búsqueda (500 si se omite) |
  | `estado` | `disponible` | Filtro opcional: `disponible`, `en_viaje`, `mantenimiento` |
  | `tamano` | `2` | Cuántos por página (máximo 100) |

  (Otros filtros opcionales: `tipo` = `scooter` o `bicicleta`, `bateriaMin`, `localidad`, `pagina`.)
- **curl:** `curl "$G/flota/vehiculos?lat=4.711&lng=-74.0721&radioMetros=150&estado=disponible&tamano=2"`
- **Resultado (real) `200`** (resumido):
  ```json
  {
    "items": [
      { "id": "veh-9999", "tipo": "scooter", "bateriaPct": 90, "estado": "disponible", "distanciaMetros": 0.0, "...": "..." },
      { "id": "veh-0015", "tipo": "scooter", "bateriaPct": 9,  "estado": "disponible", "distanciaMetros": 49.9, "...": "..." }
    ],
    "pagina": 1,
    "tamano": 2,
    "total": 8
  }
  ```
- **Cómo leerlo:** vienen del más cerca al más lejos. `total` es cuántos hay en total (8), aunque solo se muestren 2.

#### B3. ¿En qué localidad de Bogotá está un punto?

- **Postman:** **GET** · `{{gateway}}/flota/localidades/verificar` · Params `lat=4.711`, `lng=-74.0721`.
- **curl:** `curl "$G/flota/localidades/verificar?lat=4.711&lng=-74.0721"`
- **Resultado (real) `200`:** `{"dentroDeBogota":true,"localidad":{"codigo":"11","nombre":"Suba"}}`
- **Punto fuera de Bogotá o con lat/lng al revés (real) `200`:** `{"dentroDeBogota":false,"localidad":null}`

#### B4. Dirección donde está un vehículo (tercero: Nominatim)

- **Postman:** **GET** · `{{gateway}}/flota/vehiculos/veh-0001/direccion`
- **curl:** `curl "$G/flota/vehiculos/veh-0001/direccion"`
- **Resultado (real) `200`:**
  ```json
  {
    "direccion": "Carrera 70F, Campania, UPZs de Bogotá, Localidad Suba, Bogotá ciudad, ... Colombia",
    "calle": "Carrera 70F",
    "barrio": "Campania",
    "codigoPostal": "111121",
    "fuente": "OpenStreetMap Nominatim",
    "origen": "externo"
  }
  ```
- **Cómo leerlo:** `origen: "externo"` = se consultó a Nominatim ahora; si estuviera caído usaría el último dato guardado.

#### B5. Clima donde está un vehículo (tercero: Open-Meteo)

- **Postman:** **GET** · `{{gateway}}/flota/vehiculos/veh-0001/clima`
- **curl:** `curl "$G/flota/vehiculos/veh-0001/clima"`
- **Resultado:** `200` con el clima, o, cuando el tercero no responde (así salió el 2 de diciembre) `503`:
  ```json
  { "codigo": "servicio_externo_no_disponible", "mensaje": "No se pudo consultar el clima.", "detalle": { "servicio": "open-meteo", "motivo": "ConnectTimeout" } }
  ```
- **Cómo leerlo:** no es un error nuestro: Open-Meteo no contestó a tiempo. Reintente en un rato.

#### B6. MID: recomendar vehículos

- **Postman:** **GET** · `{{gateway}}/flota-mid/recomendaciones/vehiculo` · Params `lat=4.711`, `lng=-74.0721` (opcional `tipo=bicicleta`).
- **curl:** `curl "$G/flota-mid/recomendaciones/vehiculo?lat=4.711&lng=-74.0721"`
- **Resultado (real) `200`:**
  ```json
  {
    "recomendaciones": [
      { "vehiculoId": "veh-9999", "tipo": "scooter",   "distanciaMetros": 0.0,   "bateriaPct": 90, "puntaje": -180.0, "localidad": "Suba", "ubicacion": {"type":"Point","coordinates":[-74.0721,4.711]} },
      { "vehiculoId": "veh-0014", "tipo": "bicicleta", "distanciaMetros": 149.6, "bateriaPct": 81, "puntaje": -12.4,  "localidad": "Suba", "ubicacion": {"type":"Point","coordinates":[-74.07345,4.711]} },
      { "vehiculoId": "veh-0022", "tipo": "bicicleta", "distanciaMetros": 111.8, "bateriaPct": 61, "puntaje": -10.2,  "localidad": "Suba", "ubicacion": {"type":"Point","coordinates":[-74.07165,4.7119]} }
    ],
    "total": 3
  }
  ```
- **Cómo leerlo:** máximo 3, a 500 m o menos, con batería de al menos 25 % y fuera de la zona prohibida. `puntaje = distancia − batería × 2`: **más bajo es mejor**. Si no hay ninguno: `200` con `"recomendaciones": []` y `"motivo": "sin_vehiculos_cercanos"`. Si Viajes y zonas no responde: `503`.

#### B7. MID: alertas de la flota

- **Postman:** **GET** · `{{gateway}}/flota-mid/flota/alertas` · sin cuerpo.
- **curl:** `curl "$G/flota-mid/flota/alertas"`
- **Resultado (real) `200`** (resumido):
  ```json
  {
    "alertas": [
      { "vehiculoId": "veh-0015", "tipoAlerta": "bateria_baja", "prioridad": "alta", "detalle": "Batería al 9 %", "bateriaPct": 9, "localidad": "Suba", "minutosSinActualizar": 5697 },
      { "vehiculoId": "veh-0021", "tipoAlerta": "sin_actualizar", "prioridad": "media", "detalle": "Sin actualizar su ubicación hace 5883 min", "bateriaPct": 26 }
    ],
    "total": 8
  }
  ```
- **Cómo leerlo:** una alerta por problema. `tipoAlerta`: `bateria_baja`, `zona_prohibida` o `sin_actualizar`. `prioridad`: `alta` o `media`. Si aparece `"advertencias": ["zonas_no_verificadas"]`, Viajes y zonas estaba caído y no se pudo revisar la zona prohibida.

---

### C. Viajes y zonas

#### C1. Ver todas las zonas

- **Postman:** **GET** · `{{gateway}}/viajes/zonas`
- **curl:** `curl "$G/viajes/zonas"`
- **Resultado (real) `200`:** `{"content":[{"id":"zona-parqueo-occidente","nombre":"Parqueo Occidente","tipo":"parqueo","poligono":{...}}, ...]}` con 4 zonas: 2 de `parqueo`, 1 `prohibida`, 1 `recargo`.

#### C2. Ver una zona

- **Postman:** **GET** · `{{gateway}}/viajes/zonas/zona-recargo-oriente`
- **curl:** `curl "$G/viajes/zonas/zona-recargo-oriente"`
- **Resultado (real) `200`:**
  ```json
  {
    "id": "zona-recargo-oriente",
    "nombre": "Recargo Oriente",
    "tipo": "recargo",
    "poligono": { "type": "Polygon", "coordinates": [[[-74.071,4.7086],[-74.0694,4.7086],[-74.0694,4.7134],[-74.071,4.7134],[-74.071,4.7086]]] }
  }
  ```
- **Cómo leerlo:** el polígono es una lista de puntos `[longitud, latitud]` que cierra en el mismo punto donde empieza.

#### C3. ¿Un punto cae en una zona?

- **Postman:** **GET** · `{{gateway}}/viajes/zonas/verificar` · Params `lat`, `lng`.
- **Zona con recargo:** `curl "$G/viajes/zonas/verificar?lat=4.711&lng=-74.0702"`
  → **(real) `200`:** `{"permitida":true,"zonas":[{"id":"zona-recargo-oriente","nombre":"Recargo Oriente","tipo":"recargo"}]}`
- **Zona prohibida:** `curl "$G/viajes/zonas/verificar?lat=4.711&lng=-74.07165"`
  → **(real) `200`:** `{"permitida":false,"zonas":[{"id":"zona-prohibida-centro","nombre":"Prohibida Centro","tipo":"prohibida"}]}`
- **Cómo leerlo:** `permitida: false` = zona prohibida (multa al terminar el viaje ahí).

#### C4. Ver un viaje y listar viajes

- **Postman:** **GET** · `{{gateway}}/viajes/viajes/1` (uno) o `{{gateway}}/viajes/viajes` con Param `usuarioId=1000000003` (lista).
- **curl:** `curl "$G/viajes/viajes/1"` · `curl "$G/viajes/viajes?usuarioId=1000000003"`
- **Un viaje (real) `200`:**
  ```json
  { "id": 1, "usuarioId": "1000000001", "vehiculoId": "veh-0001", "estado": "iniciado", "inicioEn": "1972-05-29T20:12:14.372000Z", "finEn": null, "origen": {"type":"Point","coordinates":[180.0,90.0]}, "destino": null, "minutos": null, "zonaDestinoId": null }
  ```
  (Es uno de los viajes basura de 1972 que hay que borrar.)
- **Lista sin viajes (real) `200`:** `{"content":[],"pageNumber":0,"pageSize":10,"totalElements":0,"totalPages":0}`
- **Nota:** la ruta se ve repetida (`/viajes/viajes`): el primer `viajes` es el prefijo del gateway; el segundo es la ruta del CRUD.

---

### D. Cuentas

#### D1. Ver un usuario

- **Postman:** **GET** · `{{gateway}}/cuentas/usuarios/1000000003`
- **curl:** `curl "$G/cuentas/usuarios/1000000003"`
- **Resultado (real) `200`:** `{"cedula":"1000000003","nombreCompleto":"Camila Andrea Rojas Gómez","correo":"camila.rojas@example.com","estado":"activo"}`

#### D2. Ver la billetera

- **Postman:** **GET** · `{{gateway}}/cuentas/usuarios/1000000003/billetera`
- **curl:** `curl "$G/cuentas/usuarios/1000000003/billetera"`
- **Resultado (real) `200`:** `{"cedula":"1000000003","saldo":20000,"moneda":"COP","liquidacion_pendiente":false}`
- **Cómo leerlo:** `liquidacion_pendiente: true` significa que debe un viaje y no puede iniciar otro.

#### D3. Ver los movimientos de plata

- **Postman:** **GET** · `{{gateway}}/cuentas/usuarios/1000000003/movimientos`
- **curl:** `curl "$G/cuentas/usuarios/1000000003/movimientos"`
- **Resultado (real) `200`:**
  ```json
  { "cedula": "1000000003", "pagina": 1, "tamano": 20, "total": 1,
    "datos": [ { "monto": 20000, "tipo": "recarga", "referencia": "seed-03", "creadoEn": "2026-01-01T13:03:00Z" } ] }
  ```
- **Cómo leerlo:** `tipo` es `recarga` (entra plata) o `debito` (sale; su `referencia` es el id del viaje).

#### D4. Ver los cobros (liquidaciones) de un usuario

- **Postman:** **GET** · `{{gateway}}/cuentas/usuarios/1000000003/liquidaciones`
- **curl:** `curl "$G/cuentas/usuarios/1000000003/liquidaciones"`
- **Resultado (real) `200`:** `[]` (no tiene cobros todavía).

#### D5. MID: resumen de gasto del mes

- **Postman:** **GET** · `{{gateway}}/liquidacion/usuarios/1000000003/resumen-gasto` · Param `mes=2026-12` (formato `AAAA-MM`).
- **curl:** `curl "$G/liquidacion/usuarios/1000000003/resumen-gasto?mes=2026-12"`
- **Resultado hoy (real):** `500` `{"status":500,"error":"Internal Server Error","path":"/usuarios/1000000003/resumen-gasto"}` (error conocido; lo arregla el PR #28 de Cuentas).
- **Resultado esperado después del PR #28 (ejemplo) `200`:** `{"totalViajes":0,"gastoTotal":0,"...": "..."}` para un mes sin viajes; con viajes, el gasto sumado. Usuario que no existe: `404 usuario_no_encontrado`.

---

### E. Flujo del viaje (CAMBIA DATOS: solo para la demo)

Hacerlo en este orden; necesita `/viajes-mid` publicado y los PR de Cuentas (#28) y Viajes (#47) desplegados.

#### E1. Iniciar un viaje

- **Postman:** método **POST** · URL `{{gateway}}/viajes-mid/viajes/iniciar` · Body → raw → JSON:
  ```json
  { "usuarioId": "1000000003", "vehiculoId": "veh-0014" }
  ```
- **curl:**
  ```bash
  curl -s -w "\n%{http_code}\n" -X POST "$G/viajes-mid/viajes/iniciar" \
    -H "Content-Type: application/json" \
    -d '{"usuarioId":"1000000003","vehiculoId":"veh-0014"}'
  ```
- **Resultado (ejemplo) `201`:**
  ```json
  {
    "viaje": { "id": 7, "usuarioId": "1000000003", "vehiculoId": "veh-0014", "estado": "iniciado",
               "inicioEn": "2026-12-03T15:00:00Z", "finEn": null, "origen": {"type":"Point","coordinates":[-74.07345,4.711]}, "destino": null },
    "vehiculo": { "id": "veh-0014", "estado": "en_viaje" }
  }
  ```
- **Anote** el `viaje.id` (aquí `7`): se usa en E3.
- **Comprobar** que el vehículo quedó ocupado: `GET {{gateway}}/flota/vehiculos/veh-0014` → `"estado": "en_viaje"`.
- **Errores posibles** (todos con la forma `{"codigo","mensaje","detalle"}`):

  | Código | Código HTTP | Cuándo |
  |---|---|---|
  | `vehiculo_no_disponible` | 409 | Otro viaje ya tiene el vehículo (E2) |
  | `saldo_insuficiente` | 409 | El usuario tiene menos de 5 000 COP (E2b) |
  | `liquidacion_pendiente` | 409 | El usuario debe un viaje anterior |
  | `bateria_insuficiente` | 409 | El vehículo tiene menos de 15 % de batería |
  | `servicio_no_disponible` | 503 | Flota, Cuentas o Viajes no responden |

#### E2. Probar los errores al iniciar

- **Vehículo ocupado:** mismo **POST** a `{{gateway}}/viajes-mid/viajes/iniciar`, con otro usuario y el **mismo** vehículo:
  ```json
  { "usuarioId": "1000000008", "vehiculoId": "veh-0014" }
  ```
  → **(ejemplo) `409`** `{"codigo":"vehiculo_no_disponible","mensaje":"...","detalle":{}}`
- **E2b. Sin saldo:** usuario `1000000001` (0 COP) y un vehículo libre:
  ```json
  { "usuarioId": "1000000001", "vehiculoId": "veh-0022" }
  ```
  → **(ejemplo) `409`** `{"codigo":"saldo_insuficiente",...}` y el vehículo sigue `disponible`.

#### E3. Finalizar el viaje

- **Postman:** método **POST** · URL `{{gateway}}/viajes-mid/viajes/7/finalizar` (cambie `7` por el id de E1) · Body → raw → JSON, con el punto donde termina el viaje (aquí, la zona de recargo):
  ```json
  { "lat": 4.711, "lng": -74.0702 }
  ```
  (Aquí `lat` y `lng` van como números separados, no como `[lng, lat]`.)
- **curl:**
  ```bash
  curl -s -w "\n%{http_code}\n" -X POST "$G/viajes-mid/viajes/7/finalizar" \
    -H "Content-Type: application/json" \
    -d '{"lat":4.711,"lng":-74.0702}'
  ```
- **Resultado (ejemplo) `200`** (para un primer viaje de 10 minutos que termina en zona de recargo):
  ```json
  {
    "viaje": { "id": 7, "estado": "finalizado", "minutos": 10, "zonaDestinoId": "zona-recargo-oriente", "...": "..." },
    "multa": false,
    "minutos": 10,
    "flota": { "vehiculoId": "veh-0014", "actualizacion": "confirmada" },
    "liquidacion": {
      "estado": "liquidada",
      "desglose": { "viajeId": "7", "tarifaBase": 4500, "recargo": 900, "descuento": 2250, "total": 3150, "saldoRestante": 16850 }
    },
    "direccionDestino": { "estado": "resuelta", "direccion": "Carrera ..., Suba, Bogotá, Colombia", "atribucion": "OpenStreetMap" }
  }
  ```
- **Cómo leerlo:**
  - `minutos`: duración del viaje.
  - `liquidacion.desglose`: `tarifaBase = 1000 + 350 × minutos`; `recargo` = 20 % (zona de recargo); `descuento` = 50 % (primer viaje); `total = tarifaBase + recargo − descuento`; `saldoRestante` = saldo (20 000) − total.
  - `flota.actualizacion: "confirmada"`: el vehículo quedó `disponible` en su nueva ubicación.
  - `direccionDestino` viene de Nominatim; si falla, `estado: "degradada"` y el viaje termina igual con una advertencia.
  - Si Cuentas no respondió: `liquidacion.estado: "pendiente"` y una lista `advertencias`. El viaje no se pierde.
- **Errores posibles:** `409 viaje_no_finalizable` (ya estaba terminado: E4), `404` (el viaje no existe), `400 solicitud_invalida` (JSON mal formado o lat/lng faltantes), un error `destino_fuera_de_cobertura` (el punto de destino no está en Bogotá).

#### E4. Finalizar otra vez (debe fallar)

- Repita E3 igual: → **(ejemplo) `409`** `{"codigo":"viaje_no_finalizable","mensaje":"...","detalle":{}}`.

#### E5. Cobrar un viaje directamente (MID de Cuentas)

Normalmente lo hace solo el MID de Viajes al finalizar. Se usa a mano para probar el error de "viaje inexistente".

- **Postman:** método **POST** · URL `{{gateway}}/liquidacion/liquidaciones` · Body → raw → JSON:
  ```json
  { "viajeId": "999999" }
  ```
- **curl:**
  ```bash
  curl -s -w "\n%{http_code}\n" -X POST "$G/liquidacion/liquidaciones" \
    -H "Content-Type: application/json" -d '{"viajeId":"999999"}'
  ```
- **Resultado esperado (ejemplo) `404`:** `{"codigo":"viaje_no_encontrado","mensaje":"...","detalle":{}}` (después del PR #28; hoy responde 500).
- **Cuidado:** con un `viajeId` real que ya esté finalizado, **cobra de verdad**.

#### E6. Ver el resumen del mes después del viaje

- **GET** `{{gateway}}/liquidacion/usuarios/1000000003/resumen-gasto?mes=2026-12` → `gastoTotal` debe ser igual al `total` de E3 (3150).

Los 11 pasos de la demostración, en orden: [8-GUION-DEMO.md](8-GUION-DEMO.md).

## 3.5 Si algo sale mal

| Ve esto | Significa | Qué hacer |
|---|---|---|
| Tarda 10 a 25 s y luego responde | El servicio estaba "dormido" (arranque en frío) | Nada. Antes de la demo, súbale las réplicas mínimas a 1 |
| `{"statusCode":404,"message":"Resource not found"}` | El **gateway** no conoce esa ruta | Revise que la ruta esté bien escrita; si lo está, falta publicarla en el APIM (Jan) |
| `404` con `{"codigo": ...}` | El **servicio** respondió: no existe ese dato | Revise el id (cédula, `veh-0001`, número de viaje) |
| `401` con `no_autorizado` o `gateway_no_autorizado` | La manilla `X-Gateway-Secret` no coincide | El valor del APIM y el del servicio deben ser iguales ([7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) §4) |
| `400 fuera_de_bogota` | Latitud y longitud al revés, o punto fuera de Bogotá | `lat` ≈ 4.7 y `lng` ≈ -74 |
| `409` | Choca con el estado actual (vehículo ocupado, sin saldo, viaje ya terminado) | Es una regla de negocio, no un error del sistema |
| `500` | Error dentro del servicio | Revise los logs del Container App de ese equipo |
| `503` | Un servicio del que depende no responde | Revise que todos estén encendidos |

Siguiente: [4-DESPLEGAR-EN-AZURE.md](4-DESPLEGAR-EN-AZURE.md).
