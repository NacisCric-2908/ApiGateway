# 9. Qué estaba mal, qué se arregló y qué falta

## 9.1 Por qué no funcionaba (en palabras simples)

Cada servicio funcionaba **solo**, pero **juntos** no. Era como tres oficinas que se mandaban cartas con la dirección mal escrita:

| # | Qué pasaba | Por qué | Arreglo | Dónde |
|---|---|---|---|---|
| 1 | El MID de Viajes fallaba en todo (`gateway_no_disponible`) | Antes de cada llamada pedía un token a `/token`, y el gateway real no tiene esa ruta | Token opcional: si `/token` da 404, sigue sin token | [Viajes PR #47](https://github.com/JonathanOSC/Viaje-y-Zonas/pull/47) |
| 2 | El MID de Viajes no podía guardar el viaje | Llamaba `/viajes` en vez de `/viajes/viajes` (le faltaba la ruta después del prefijo) | Rutas corregidas | PR #47 |
| 3 | El MID de Viajes cobraba en la oficina equivocada | Llamaba al CRUD de Cuentas (`/cuentas/liquidaciones`) en vez del MID (`/liquidacion/liquidaciones`) | Ruta corregida | PR #47 |
| 4 | El MID de Cuentas respondía 500 en todo | Sus errores propios (viaje no encontrado, saldo insuficiente…) no tenían quién los atrapara y salían como 500 | Manejador de errores con el código correcto (404, 409, 503) | [Cuentas PR #28](https://github.com/aguapanela-a/Rodar-Cuentas/pull/28) |
| 5 | Cobrar fallaba si el viaje terminaba fuera de toda zona | Preguntaba por la zona `null` | Sin zona = sin recargo | PR #28 |
| 6 | El resumen de gasto daba 500 o 404 | Viajes sin terminar rompían la cuenta; un mes vacío daba error | Solo cuenta viajes terminados; mes vacío = ceros; usuario inexistente = 404 | PR #28 |
| 7 | Nadie podía llamar al MID de Viajes desde fuera | No está publicado en el gateway | Jan lo publica | [7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) §2 |
| 8 | La primera recomendación de Flota daba 503 | El MID de Flota esperaba un servicio de tokens que tardaba en despertar | Token opcional | [ApiFlotaMID PR #2](https://github.com/NacisCric-2908/ApiFlotaMID/pull/2) (**ya en `main`**) |
| 9 | Jan no podía importar los contratos de Flota | FastAPI los genera en OpenAPI 3.1 y el APIM solo acepta 3.0 | `docs/openapi-3.0.3.json` en los dos repos | [ApiFlota PR #1](https://github.com/NacisCric-2908/ApiFlota/pull/1) y PR #2 (**ya en `main`**) |
| 10 | Hay viajes basura con fecha de 1972 | Se crearon desde el Swagger con los valores de ejemplo | Borrarlos | [4-DESPLEGAR-EN-AZURE.md](4-DESPLEGAR-EN-AZURE.md) §4.4 (Viajes) |
| 11 | Viajes no usaba su API de tercero en ningún endpoint (lo exige el X1 §7) | El código de Nominatim existía pero nadie lo llamaba | `finalizar` devuelve `direccionDestino`; si Nominatim falla, el viaje termina igual con una advertencia | PR #47 |

Todas las correcciones tienen pruebas automáticas: Viajes 88, Cuentas 58, Flota CRUD 150, Flota MID 150.

## 9.2 Lista de tareas (marque al terminar)

**Cuentas**
- [ ] Aprobar el CI del PR #28 ("Approve and run"), revisarlo y fusionarlo a `main` (se despliega solo).
- [ ] Revisar las variables del MID (`API_VIAJES_GATEWAY`, `API_CUENTAS_URL`, `API_SECRET_KEY`): [4-DESPLEGAR-EN-AZURE.md](4-DESPLEGAR-EN-AZURE.md) §4.4.

**Viajes y zonas**
- [ ] Aprobar el CI del PR #47, revisarlo, fusionarlo a `develop` y luego `develop` → `main` (se despliega solo).
- [ ] Borrar los viajes basura de 1972.

**Jan (gateway)**
- [ ] **Revisar el plan del APIM** (*Consumption* = gratis; *Developer* = ~50 USD/mes): §6 de su guía.
- [ ] Publicar `/viajes-mid`: §2.
- [ ] Confirmar que estén publicadas las operaciones `POST` y `PATCH` que usan los MID: §3.
- [ ] Cambiar el secreto del gateway por uno propio: §4.
- [ ] (Opcional) Encender tokens y alcances: §5.

**Flota**
- [x] PR #1 (ApiFlota) y PR #2 (ApiFlotaMID) fusionados y pasados a `main`.
- [x] Documentación de los dos repos apuntando al gateway real.
- [ ] Subir las versiones nuevas a Azure (configurar el CD o hacerlo a mano): [4-DESPLEGAR-EN-AZURE.md](4-DESPLEGAR-EN-AZURE.md) §4.4.

**Todos**
- [ ] Alerta de presupuesto en cada suscripción.
- [ ] Correr la colección de Postman (carpetas 0 a 3) y ensayar la demo ([8-GUION-DEMO.md](8-GUION-DEMO.md)).
- [ ] Leer [6-PREGUNTAS-DEL-PROFE.md](6-PREGUNTAS-DEL-PROFE.md).

## 9.3 ¿Cómo sé que ya quedó?

```bash
G=https://rodar-api-gateway.azure-api.net
curl -s -o /dev/null -w "Cuentas (PR #28): %{http_code}  ← debe ser 200\n" "$G/liquidacion/usuarios/1000000003/resumen-gasto?mes=2026-12"
curl -s -o /dev/null -w "MID Viajes publicado: %{http_code}  ← debe ser 200\n" "$G/viajes-mid/health"
```

Cuando los dos den 200, la carpeta 4 de Postman (la demo completa) debería pasar entera.
