# 2. ¿Cómo se conecta todo?

## 2.1 El camino de una petición

Cuando usted llama `GET https://rodar-api-gateway.azure-api.net/flota/vehiculos/veh-0014`, pasa esto:

```mermaid
sequenceDiagram
    actor Usted as Usted (Postman)
    participant GW as Gateway (APIM)
    participant F as CRUD Flota

    Usted->>GW: GET /flota/vehiculos/veh-0014
    Note over GW: 1. Mira el prefijo /flota → va para Flota<br/>2. Le quita /flota<br/>3. Le pone X-Gateway-Secret
    GW->>F: GET /vehiculos/veh-0014 + X-Gateway-Secret
    Note over F: ¿Trae la manilla correcta?<br/>Sí → busca el vehículo
    F-->>GW: 200 {"id":"veh-0014","bateriaPct":81,...}
    GW-->>Usted: 200 (la misma respuesta)
```

## 2.2 Mapa de rutas (lo más importante de todo el documento)

Siempre se empieza por `https://rodar-api-gateway.azure-api.net` y se le pega el **prefijo** del servicio:

| Prefijo | Va a | Rutas útiles (después del prefijo) | ¿Funciona hoy? |
|---|---|---|---|
| `/flota` | CRUD Flota | `GET /vehiculos`, `GET /vehiculos/{id}`, `PATCH /vehiculos/{id}/estado`, `GET /localidades/verificar?lat&lng`, `GET /vehiculos/{id}/clima`, `GET /vehiculos/{id}/direccion`, `GET /health` | Sí |
| `/flota-mid` | MID Flota | `GET /recomendaciones/vehiculo?lat&lng`, `GET /flota/alertas`, `GET /health` | Sí (la 1.ª llamada puede tardar) |
| `/viajes` | CRUD Viajes y zonas | `GET /viajes`, `GET /viajes/{id}`, `POST /viajes`, `PATCH /viajes/{id}`, `GET /zonas`, `GET /zonas/{id}`, `GET /zonas/verificar?lat&lng`, `GET /health` | Sí |
| `/viajes-mid` | MID Viajes | `POST /viajes/iniciar`, `POST /viajes/{id}/finalizar`, `GET /health` | **No**: Jan debe publicarlo |
| `/cuentas` | CRUD Cuentas | `GET /usuarios/{cedula}`, `GET /usuarios/{cedula}/billetera`, `GET /usuarios/{cedula}/movimientos`, `GET /usuarios/{cedula}/liquidaciones`, `POST /liquidaciones`, `GET /health` | Sí |
| `/liquidacion` | MID Cuentas | `POST /liquidaciones` `{viajeId}`, `GET /usuarios/{cedula}/resumen-gasto?mes=AAAA-MM` | Publicado, pero responde **500** hasta que Cuentas fusione su PR #28 |

**Ejemplos completos** (copie y pegue en el navegador, son solo lecturas):

- `https://rodar-api-gateway.azure-api.net/flota/vehiculos/veh-0014`
- `https://rodar-api-gateway.azure-api.net/flota-mid/recomendaciones/vehiculo?lat=4.711&lng=-74.0721`
- `https://rodar-api-gateway.azure-api.net/viajes/zonas/verificar?lat=4.711&lng=-74.0702`
- `https://rodar-api-gateway.azure-api.net/cuentas/usuarios/1000000003/billetera`

> **Ojo con dos rutas parecidas:** `/cuentas/liquidaciones` (CRUD de Cuentas) **crea un cobro pendiente** cuando empieza un viaje. `/liquidacion/liquidaciones` (MID de Cuentas) **cobra** el viaje cuando termina. Antes el MID de Viajes llamaba a la equivocada; por eso no cobraba.

## 2.3 Quién le pregunta a quién

```mermaid
flowchart LR
    CLI["Cliente / Postman"] --> GW{{"Gateway (APIM)"}}

    GW -->|"/flota"| FC["CRUD Flota"]
    GW -->|"/flota-mid"| FM["MID Flota"]
    GW -->|"/viajes"| VC["CRUD Viajes"]
    GW -.->|"/viajes-mid (falta)"| VM["MID Viajes"]
    GW -->|"/cuentas"| CC["CRUD Cuentas"]
    GW -->|"/liquidacion"| CM["MID Cuentas"]

    FM -->|"directo (mismo equipo)"| FC
    FM -->|"¿zona prohibida? por el gateway"| GW
    CM -->|"directo (mismo equipo)"| CC
    CM -->|"datos del viaje y la zona, por el gateway"| GW
    VM -->|"saldo, vehículo, crear viaje, cobrar: todo por el gateway"| GW
```

**La regla:** un MID puede hablarle **directo a su propio CRUD** (son del mismo equipo). Para hablar con **otro equipo**, siempre pasa por el gateway. Así lo pide el enunciado: cada equipo solo conoce la URL del gateway y el contrato del otro.

## 2.4 Un viaje completo, paso a paso

**Iniciar** (`POST /viajes-mid/viajes/iniciar` con `{"usuarioId":"1000000003","vehiculoId":"veh-0014"}`):

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant GW as Gateway
    participant VM as MID Viajes
    participant CC as CRUD Cuentas
    participant FC as CRUD Flota
    participant VC as CRUD Viajes

    U->>GW: POST /viajes-mid/viajes/iniciar
    GW->>VM: (sin prefijo, con secreto)
    VM->>CC: ¿Cuánta plata tiene? (billetera)
    VM->>CC: ¿Debe algo? (liquidaciones pendientes)
    VM->>FC: ¿El vehículo está libre y con batería?
    VM->>FC: Apártalo (estado = en_viaje)
    VM->>VC: Crea el viaje
    Note over VM,VC: Si crear el viaje falla,<br/>el MID libera el vehículo
    VM->>CC: Deja un cobro pendiente con la referencia del viaje
    VM-->>U: 201 viaje iniciado
```

**Finalizar** (`POST /viajes-mid/viajes/{id}/finalizar` con `{"lat":4.711,"lng":-74.0702}`):

```mermaid
sequenceDiagram
    autonumber
    actor U as Usuario
    participant VM as MID Viajes
    participant FC as CRUD Flota
    participant VC as CRUD Viajes
    participant CM as MID Cuentas
    participant CC as CRUD Cuentas

    U->>VM: POST /viajes/{id}/finalizar (por el gateway)
    VM->>VC: ¿El viaje está iniciado?
    VM->>FC: ¿El punto está en Bogotá?
    VM->>VC: ¿El punto cae en alguna zona? (prohibida = multa)
    VM->>VC: Cierra el viaje (minutos, destino)
    VM->>FC: Libera el vehículo con su nueva ubicación
    VM->>CM: Cobra el viaje {viajeId}
    CM->>VC: Datos del viaje y de la zona de destino
    CM->>CC: Descuenta la plata (referencia = id del viaje)
    CM-->>VM: tarifa, recargo, descuento, total, saldo restante
    VM-->>U: 200 viaje + flota + liquidación + dirección (Nominatim)
```

## 2.5 ¿Cuánto cuesta un viaje?

| Concepto | Regla |
|---|---|
| Tarifa base | `1000 + 350 × minutos` |
| Recargo | +20 % de la tarifa base si termina en una zona de tipo **recargo** |
| Descuento | −50 % de la tarifa base si es el **primer viaje** del usuario |
| Total | `tarifa base + recargo − descuento` |

**Ejemplo:** primer viaje de 10 minutos que termina en la zona de recargo.

```
tarifa base = 1000 + 350 × 10 = 4500
recargo     = 20 % de 4500     =  900
descuento   = 50 % de 4500     = 2250
total       = 4500 + 900 − 2250 = 3150 COP
```

Si la billetera no alcanza, la respuesta dice `saldo_insuficiente` y el cobro queda **pendiente**; con un cobro pendiente el usuario no puede iniciar otro viaje.

## 2.6 Cómo responden los errores

Todas las APIs del clúster responden los errores con la misma forma:

```json
{ "codigo": "vehiculo_no_disponible", "mensaje": "El vehículo no está disponible", "detalle": {} }
```

Los programas deben fijarse en `codigo` (no cambia), no en `mensaje` (es para personas).

Los errores que vienen **del propio gateway** tienen otra forma, y sirven para saber dónde está el problema:

```json
{ "statusCode": 404, "message": "Resource not found" }
```

Eso significa: "el gateway no conoce esa ruta" (está mal escrita o Jan no la ha publicado). No llegó a ningún servicio.

Siguiente: [3-PROBAR-CON-POSTMAN-Y-CURL.md](3-PROBAR-CON-POSTMAN-Y-CURL.md).
