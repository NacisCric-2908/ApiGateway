# 3. Probar las APIs con Postman y con curl

Hay dos formas de llamar a las APIs:

- **Postman**: un programa con botones. Lo más fácil.
- **curl**: un comando de la terminal. Sirve para copiar y pegar, y para scripts.

Las dos hacen exactamente lo mismo.

## 3.1 Antes de empezar: dos reglas

1. **Las carpetas 0 a 3 son solo lecturas** (`GET`). Córralas cuantas veces quiera: no cambian nada.
2. **La carpeta 4 cambia datos reales** en Azure: aparta vehículos y **cobra plata** a los usuarios de prueba. Úsela solo para ensayar la demo, y cada vez con otro usuario y otro vehículo.

## 3.2 Postman, paso a paso

1. Instale Postman (<https://www.postman.com/downloads/>) o use la versión web. Cree una cuenta gratis si se la pide.
2. **Importar la colección:** botón **Import** (arriba a la izquierda) → arrastre el archivo [rodar-cluster.postman_collection.json](rodar-cluster.postman_collection.json) → **Import**.
   - Si no tiene el archivo: en GitHub ábralo, botón **Raw**, copie la dirección y en Postman **Import → Link**.
3. A la izquierda aparece **"Rodar · clúster completo (Azure)"** con 5 carpetas.
4. Abra cualquier petición (por ejemplo `1. Flota → Un vehículo`) y presione **Send**.
5. Abajo sale la respuesta: el **código** (arriba a la derecha, p. ej. `200 OK`), el **tiempo** y el **cuerpo** en JSON. La pestaña **Test Results** dice si salió lo esperado (verde) o no (rojo).

**Las variables** (clic en la colección → pestaña **Variables**):

| Variable | Valor inicial | Qué es |
|---|---|---|
| `gateway` | `https://rodar-api-gateway.azure-api.net` | La dirección del gateway. Si cambia, solo se cambia aquí |
| `usuario` | `1000000003` | Usuario con saldo (20 000 COP) |
| `usuarioOtro` | `1000000008` | Otro usuario con saldo (para el paso 5) |
| `usuarioSinSaldo` | `1000000001` | Usuario con 0 COP |
| `vehiculo` | `veh-0014` | Se reemplaza solo en el paso 3 |
| `vehiculoOtro` | `veh-0022` | Para el paso 6 |
| `viaje` | `1` | Se reemplaza solo en el paso 4 |
| `lat`, `lng` | `4.711`, `-74.0721` | Un punto de Suba con vehículos cerca |
| `mes` | `2026-12` | Se calcula solo con la fecha de hoy |

En una petición, `{{gateway}}` significa "pegue aquí el valor de la variable `gateway`".

**Correr una carpeta entera:** clic derecho en la carpeta → **Run folder** → **Run**. Postman ejecuta todas las peticiones en orden y muestra cuáles pasaron.

**Lo que hoy da rojo (y es normal):**

| Petición | Por qué | Se arregla cuando |
|---|---|---|
| `MID Viajes /health` y toda la carpeta 4 | `/viajes-mid` no está publicado en el gateway | Jan lo publique ([7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md)) |
| `MID: resumen de gasto del mes` | El MID de Cuentas responde 500 | Cuentas fusione y despliegue su PR #28 |

## 3.3 Lo mismo con curl

Abra una terminal (en Windows, **Git Bash** o **WSL**) y defina la dirección una sola vez:

```bash
G=https://rodar-api-gateway.azure-api.net
```

`curl URL` hace un `GET`. Para ver también el código de respuesta, agregue `-w "\n%{http_code}\n"`. Para que el JSON se vea bonito, agregue `| python3 -m json.tool`.

### ¿Está vivo cada servicio?

```bash
curl "$G/flota/health"        # {"estado":"ok"}
curl "$G/flota-mid/health"    # {"estado":"ok"}
curl "$G/viajes/health"       # {"status":"UP",...}
curl "$G/cuentas/health"      # {"estado":"ok","servicio":"cuentas-crud"}
curl "$G/viajes-mid/health"   # hoy: 404 Resource not found (falta publicarlo)
```

### Flota

```bash
curl "$G/flota/vehiculos/veh-0014"
curl "$G/flota/vehiculos?lat=4.711&lng=-74.0721&radioMetros=300&estado=disponible"
curl "$G/flota/localidades/verificar?lat=4.711&lng=-74.0721"   # {"dentroDeBogota":true,"localidad":{"codigo":"11","nombre":"Suba"}}
curl "$G/flota/vehiculos/veh-0001/clima"                       # Open-Meteo
curl "$G/flota/vehiculos/veh-0001/direccion"                   # Nominatim
curl "$G/flota-mid/recomendaciones/vehiculo?lat=4.711&lng=-74.0721"
curl "$G/flota-mid/flota/alertas"
```

Respuesta real de la recomendación (resumida):

```json
{
  "recomendaciones": [
    {"vehiculoId": "veh-9999", "distanciaMetros": 0.0,   "bateriaPct": 90, "puntaje": -180.0},
    {"vehiculoId": "veh-0014", "distanciaMetros": 149.6, "bateriaPct": 81, "puntaje": -12.4},
    {"vehiculoId": "veh-0022", "distanciaMetros": 111.8, "bateriaPct": 61, "puntaje": -10.2}
  ],
  "total": 3
}
```

El puntaje es `distancia − batería × 2`: **más bajo es mejor** (cerca y con batería). `veh-9999` es un vehículo de prueba que alguien creó justo en el punto.

### Viajes y zonas

```bash
curl "$G/viajes/zonas"
curl "$G/viajes/zonas/zona-recargo-oriente"
curl "$G/viajes/zonas/verificar?lat=4.711&lng=-74.0702"    # permitida: true, zona de recargo
curl "$G/viajes/zonas/verificar?lat=4.711&lng=-74.07165"   # permitida: false (prohibida)
curl "$G/viajes/viajes?usuarioId=1000000003"
```

### Cuentas

```bash
curl "$G/cuentas/usuarios/1000000003"
curl "$G/cuentas/usuarios/1000000003/billetera"       # {"cedula":"1000000003","saldo":20000,"moneda":"COP","liquidacion_pendiente":false}
curl "$G/cuentas/usuarios/1000000003/movimientos"
curl "$G/cuentas/usuarios/1000000003/liquidaciones"
curl "$G/liquidacion/usuarios/1000000003/resumen-gasto?mes=2026-12"   # 200 después del PR #28
```

### El flujo del viaje (CAMBIA DATOS: solo para la demo)

```bash
J='Content-Type: application/json'

# Iniciar (201). Anote el número que sale en "viaje": {"id": ...}
curl -s -w "\n%{http_code}\n" -X POST "$G/viajes-mid/viajes/iniciar" -H "$J" \
  -d '{"usuarioId":"1000000003","vehiculoId":"veh-0014"}'

# Finalizar en la zona de recargo (200). Cambie 7 por el id del viaje
curl -s -w "\n%{http_code}\n" -X POST "$G/viajes-mid/viajes/7/finalizar" -H "$J" \
  -d '{"lat":4.711,"lng":-74.0702}'
```

- `-X POST` dice el método.
- `-H` agrega una cabecera (aquí, "le mando JSON").
- `-d` es el cuerpo que se envía.

Los 11 pasos completos, con lo que debe salir en cada uno: [8-GUION-DEMO.md](8-GUION-DEMO.md).

## 3.4 Si algo sale mal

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
