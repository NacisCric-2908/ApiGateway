# Curls para probar API MID y API CRUD

Todas las peticiones pasan por el gateway:

| API | Base |
|---|---|
| API MID (liquidación) | `https://rodar-api-gateway.azure-api.net/liquidacion` |
| API CRUD (cuentas) | `https://rodar-api-gateway.azure-api.net/cuentas` |

## Antes de empezar

Los comandos están pensados para **bash** (Linux, macOS, WSL o Git Bash). En PowerShell usa `curl.exe` y escapa las comillas del `-d`.

Define el secreto del gateway una sola vez en la terminal (no lo dejes escrito en el archivo):

```bash
export SECRET="el-valor-de-X-Gateway-Secret"
```

Datos de prueba que se usan en todo el documento:

- Usuario principal: `1000000001`
- Usuario para crear, editar y desactivar: `1000000002` (así no tocas el usuario principal)
- Referencia: `cs_test_a0xBusK51AuckiPo3bjHxKducYGOgNs0zXZXv7BFmbJXLfbov6DsW16V96`

---

## 1. API MID (`/liquidacion`)

### POST /liquidaciones

```bash
curl -i -X POST "https://rodar-api-gateway.azure-api.net/liquidacion/liquidaciones" \
  -H "X-Gateway-Secret: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{"viajeId": 1}'
```

### POST /recargar-saldo/{cedula}

Devuelve la URL de Stripe Checkout como texto plano. Para pagar en modo test usa la tarjeta `4242 4242 4242 4242`, cualquier fecha futura y cualquier CVC.

```bash
curl -i -X POST "https://rodar-api-gateway.azure-api.net/liquidacion/recargar-saldo/1000000001" \
  -H "X-Gateway-Secret: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{"valor": 6000}'
```

> Si el campo del DTO no se llama `valor`, cambia el nombre en el JSON.

### GET /usuarios/{id}/resumen-gasto?mes

`mes` es un `YearMonth`, así que va en formato `yyyy-MM`.

```bash
curl -i "https://rodar-api-gateway.azure-api.net/liquidacion/usuarios/1000000001/resumen-gasto?mes=2026-12" \
  -H "X-Gateway-Secret: $SECRET"
```

---

## 2. API CRUD (`/cuentas`)

### Billetera

#### GET /usuarios/{id}/billetera

```bash
curl -i "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000001/billetera" \
  -H "X-Gateway-Secret: $SECRET"
```

### Liquidaciones

#### POST /liquidaciones

```bash
curl -i -X POST "https://rodar-api-gateway.azure-api.net/cuentas/liquidaciones" \
  -H "X-Gateway-Secret: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "cedula": "1000000001",
    "referencia": "cs_test_a0xBusK51AuckiPo3bjHxKducYGOgNs0zXZXv7BFmbJXLfbov6DsW16V96"
  }'
```

#### GET /usuarios/{usuarioId}/liquidaciones

```bash
curl -i "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000001/liquidaciones" \
  -H "X-Gateway-Secret: $SECRET"
```

#### PATCH /liquidaciones/{liquidacionId}

El `liquidacionId` es la referencia de Stripe. Falta el body de este endpoint: si lo requiere, agrégalo con `-d '{...}'` y el header `Content-Type: application/json`.

```bash
curl -i -X PATCH "https://rodar-api-gateway.azure-api.net/cuentas/liquidaciones/cs_test_a0xBusK51AuckiPo3bjHxKducYGOgNs0zXZXv7BFmbJXLfbov6DsW16V96" \
  -H "X-Gateway-Secret: $SECRET"
```

### Movimientos

#### POST /usuarios/{usuarioId}/movimientos

`tipo` debe ser `recarga` o `debito`. `monto` es un número entero (`Long`). `descripcion` es opcional (máx. 255 caracteres).

```bash
curl -i -X POST "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000001/movimientos" \
  -H "X-Gateway-Secret: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "tipo": "recarga",
    "monto": 6000,
    "referencia": "cs_test_a0xBusK51AuckiPo3bjHxKducYGOgNs0zXZXv7BFmbJXLfbov6DsW16V96",
    "descripcion": "Recarga de prueba"
  }'
```

> Si el webhook de Stripe ya registró un movimiento con esa referencia, puede responder error por duplicado. En ese caso cambia la referencia por otra, por ejemplo `prueba-001`.

#### GET /usuarios/{usuarioId}/movimientos

Parámetros opcionales: `tipo`, `pagina` (mínimo 1, por defecto 1) y `tamano` (entre 1 y 100, por defecto 20).

```bash
# Con los valores por defecto
curl -i "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000001/movimientos" \
  -H "X-Gateway-Secret: $SECRET"

# Filtrando por tipo y con paginación
curl -i "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000001/movimientos?tipo=recarga&pagina=1&tamano=20" \
  -H "X-Gateway-Secret: $SECRET"
```

### Usuarios

#### POST /usuarios

`segundoNombre` y `segundoApellido` son opcionales. La cédula solo admite dígitos (máx. 20).

```bash
curl -i -X POST "https://rodar-api-gateway.azure-api.net/cuentas/usuarios" \
  -H "X-Gateway-Secret: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "cedula": "1000000002",
    "primerNombre": "Ana",
    "segundoNombre": "Maria",
    "primerApellido": "Gomez",
    "segundoApellido": "Perez",
    "correo": "ana.gomez@example.com"
  }'
```

#### GET /usuarios

Parámetros opcionales: `estado` (`activo` o `inactivo`), `correo` (con formato válido), `pagina` y `tamano`.

```bash
# Con los valores por defecto
curl -i "https://rodar-api-gateway.azure-api.net/cuentas/usuarios" \
  -H "X-Gateway-Secret: $SECRET"

# Con filtros y paginación
curl -i "https://rodar-api-gateway.azure-api.net/cuentas/usuarios?estado=activo&correo=ana.gomez@example.com&pagina=1&tamano=20" \
  -H "X-Gateway-Secret: $SECRET"
```

#### GET /usuarios/{id}

```bash
curl -i "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000001" \
  -H "X-Gateway-Secret: $SECRET"
```

#### PUT /usuarios/{id}

Reemplaza los datos del usuario. Todos los campos obligatorios deben ir en el body.

```bash
curl -i -X PUT "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000002" \
  -H "X-Gateway-Secret: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{
    "primerNombre": "Ana",
    "segundoNombre": "Maria",
    "primerApellido": "Gomez",
    "segundoApellido": "Perez",
    "correo": "ana.gomez.nuevo@example.com"
  }'
```

#### PATCH /usuarios/{id}

`estado` debe ser `activo` o `inactivo`.

```bash
curl -i -X PATCH "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000002" \
  -H "X-Gateway-Secret: $SECRET" \
  -H "Content-Type: application/json" \
  -d '{"estado": "inactivo"}'
```

#### DELETE /usuarios/{id}

Desactiva el usuario. Responde `204 No Content` sin body.

```bash
curl -i -X DELETE "https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000002" \
  -H "X-Gateway-Secret: $SECRET"
```
