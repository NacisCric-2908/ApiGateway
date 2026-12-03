# 7. Para Jan: lo que falta en el gateway (Azure API Management)

Gateway: `https://rodar-api-gateway.azure-api.net`, grupo de recursos `rodar`. Los §1 a §4 son necesarios para la demo; el §5 es opcional y da puntos; el §6 evita que se acabe el crédito.

**En una frase:** falta publicar el MID de Viajes (`/viajes-mid`) y revisar que estén publicadas las operaciones que escriben (`POST`, `PATCH`). Todo lo demás ya funciona.

Los comandos `az` se pegan en el **Cloud Shell** del portal (ícono `>_`).

## 1. Lo que ya funciona (probado el 2 de diciembre, solo con GET)

| Sufijo de API | Backend | OK |
|---|---|---|
| `flota` | CRUD Flota | sí |
| `flota-mid` | MID Flota | sí |
| `viajes` | CRUD Viajes y zonas | sí |
| `cuentas` | CRUD Cuentas | sí |
| `liquidacion` | MID Cuentas | publicado; respondía 500 por un error de Cuentas, que corrige su PR #28 |
| `viajes-mid` | MID Viajes | **no existe**: ver §2 |

## 2. Publicar el MID de Viajes (lo único que bloquea la demo)

**Portal:** APIs → *+ Add API* → *OpenAPI*.

| Campo | Valor |
|---|---|
| OpenAPI specification | `https://raw.githubusercontent.com/JonathanOSC/Viaje-y-Zonas/develop/docs/openapi-mid.yaml` (ya está en 3.0.3) |
| Web service URL | `https://viajes-mid.mangobeach-f9825020.northcentralus.azurecontainerapps.io` |
| API URL suffix | `viajes-mid` |
| Subscription required | desmarcado, igual que las demás APIs |

**Lo mismo por CLI** (Cloud Shell):

```bash
az apim api import -g rodar --service-name rodar-api-gateway \
  --api-id viajes-mid --path viajes-mid --display-name "Viajes MID" \
  --specification-format OpenApi \
  --specification-url https://raw.githubusercontent.com/JonathanOSC/Viaje-y-Zonas/develop/docs/openapi-mid.yaml \
  --service-url https://viajes-mid.mangobeach-f9825020.northcentralus.azurecontainerapps.io \
  --subscription-required false
```

Después agregue a esta API la política del secreto (§4) y pruebe:

```bash
G=https://rodar-api-gateway.azure-api.net
curl -i "$G/viajes-mid/health"    # 200 (si /health no está en el contrato, agregue la operación GET /health)
```

## 3. Revisar que estén publicadas las operaciones que escriben

API Management **solo reenvía las operaciones definidas**; las que no están responden 404. Los MID necesitan estas, además de las GET:

| API | Operación | La usa |
|---|---|---|
| `viajes` | `POST /viajes`, `PATCH /viajes/{viaje_id}` | MID Viajes (crear y cerrar el viaje) |
| `flota` | `PATCH /vehiculos/{id}/estado`, `GET /localidades/verificar` | MID Viajes |
| `cuentas` | `POST /liquidaciones`, `GET /usuarios/{id}/liquidaciones`, `GET /usuarios/{id}/billetera` | MID Viajes |
| `liquidacion` | `POST /liquidaciones`, `GET /usuarios/{id}/resumen-gasto` | MID Viajes, demo |
| `viajes` | `GET /zonas/verificar`, `GET /zonas/{id}`, `GET /viajes`, `GET /viajes/{id}` | MID Flota, MID Cuentas |

```bash
for api in viajes flota cuentas liquidacion viajes-mid flota-mid; do
  echo "== $api"; az apim api operation list -g rodar --service-name rodar-api-gateway --api-id $api \
    --query "[].{m:method,u:urlTemplate}" -o tsv
done
```

(Los `--api-id` pueden ser distintos a los sufijos: `az apim api list -g rodar --service-name rodar-api-gateway -o table`.)

Si importa contratos de Flota, use los **3.0.3**: `ApiFlota/docs/openapi-3.0.3.json` y `ApiFlotaMID/docs/openapi-3.0.3.json` (PR #1 y #2 de Flota).

## 4. Secreto hacia los servicios (`X-Gateway-Secret`)

Hoy todos los servicios usan el valor de desarrollo que viene por defecto en los repositorios (que son públicos). Para la demo funciona, pero cualquiera que lea los repos podría saltarse el gateway, y el profe puede preguntar. La forma limpia es un *named value* secreto y una política única en **All APIs**:

```bash
az apim nv create -g rodar --service-name rodar-api-gateway \
  --named-value-id gateway-secret --display-name gateway-secret \
  --value "$(openssl rand -hex 24)" --secret true
```

Política (*All APIs → Inbound processing → </>*):

```xml
<inbound>
    <base />
    <!-- override: descarta cualquier X-Gateway-Secret que mande el cliente -->
    <set-header name="X-Gateway-Secret" exists-action="override">
        <value>{{gateway-secret}}</value>
    </set-header>
</inbound>
```

**Si cambia el valor**, avise antes: cada servicio debe tener **el mismo** valor o responderá 401.

| Servicio | Variable en su Container App |
|---|---|
| CRUD Flota | `GATEWAY_SECRET` |
| MID Flota | `GATEWAY_SECRET` |
| CRUD Viajes | `GATEWAY_SECRET` |
| MID Viajes | `VIAJES_MID_GATEWAY_SECRET` (opcional; si no está, no lo exige) |
| CRUD y MID Cuentas | `API_SECRET_KEY` |

Los secretos de llamadas directas dentro de un mismo grupo (MID Flota → CRUD Flota con `FLOTA_CRUD_SECRET`; MID Cuentas → CRUD Cuentas con `API_SECRET_KEY`) deben ser iguales al del CRUD correspondiente.

## 5. (Opcional) Tokens y alcances para los pasos 1 y 2 de la demo

El guion del X1 empieza con "token sin credenciales → 401" y "token del MID Flota llamando `/viajes/iniciar` → 403". Con el APIM abierto esos dos pasos no se pueden mostrar. La opción más barata reutiliza el servicio de tokens que ya está hecho y probado (`ApiGateway/tokens`: OAuth2 *client credentials*, JWT RS256, emisor `rodar-gateway`, audiencia `rodar`, claim `scope` separado por espacios, JWKS en `/.well-known/jwks.json`).

1. **Desplegar `rodar-tokens`** como Container App de consumo con mínimo 0 réplicas (costo ≈ 0). Las llaves y `CLIENTES_JSON` se generan con `ApiGateway/scripts/03-secretos-produccion.sh` (ver [docs/despliegue-azure.md](https://github.com/NacisCric-2908/ApiGateway/blob/main/docs/despliegue-azure.md) del repo `ApiGateway`; solo hace falta el servicio de tokens, no KrakenD).
2. **API `token` en APIM:** sufijo vacío, operación `POST /token`, backend = URL del Container App `rodar-tokens`, sin validación.
3. **Política en cada API protegida** (ejemplo para `viajes-mid`; cambie el alcance según la tabla):

```xml
<inbound>
    <base />
    <validate-jwt header-name="Authorization" require-scheme="Bearer"
                  failed-validation-httpcode="401" failed-validation-error-message="Token ausente o no válido"
                  output-token-variable-name="jwt">
        <!-- n y e se copian de https://<rodar-tokens>/.well-known/jwks.json (keys[0].n y keys[0].e) -->
        <issuer-signing-keys>
            <key n="<keys[0].n>" e="<keys[0].e>" />
        </issuer-signing-keys>
        <issuers><issuer>rodar-gateway</issuer></issuers>
        <audiences><audience>rodar</audience></audiences>
    </validate-jwt>
    <choose>
        <when condition="@(!((Jwt)context.Variables[&quot;jwt&quot;]).Claims.GetValueOrDefault(&quot;scope&quot;, &quot;&quot;).Split(' ').Contains(&quot;viajes:iniciar&quot;))">
            <return-response>
                <set-status code="403" reason="Forbidden" />
                <set-header name="Content-Type" exists-action="override"><value>application/json</value></set-header>
                <set-body>{"codigo":"sin_alcance","mensaje":"El token no tiene el alcance requerido","detalle":{}}</set-body>
            </return-response>
        </when>
    </choose>
</inbound>
```

| API | Alcance (X1 §3) | Cliente que lo tiene |
|---|---|---|
| `flota` (GET) | `vehiculos:leer` | mid-viajes |
| `flota` (PATCH estado) | `vehiculos:escribir` | mid-viajes |
| `cuentas` | `usuarios:leer`, `billetera:escribir` | mid-viajes |
| `liquidacion` | `billetera:escribir` | mid-viajes |
| `viajes` (viajes) | `viajes:leer` (y `viajes:escribir` para POST/PATCH) | mid-cuentas, mid-viajes |
| `viajes` (zonas) | `zonas:leer` | mid-flota, mid-cuentas, mid-viajes |
| `viajes-mid` | p. ej. `viajes:iniciar` | cliente de la demo / administrador |

4. **Encender el token en los MID**: los MID de Flota y Viajes ya soportan los dos modos. Con `CLIENT_ID`/`CLIENT_SECRET` (Flota) o `GATEWAY_TOKEN_URL`/`GATEWAY_CLIENT_ID`/`GATEWAY_CLIENT_SECRET` (Viajes) configurados, piden token y envían `Bearer`; si no, van sin token. El MID de Cuentas (Java) **no** pide token: habría que agregarle eso antes de proteger `viajes` para él, o excluir a Cuentas de la validación.

Haga esto **solo cuando el flujo completo ya funcione sin tokens**. Si no alcanza, en la sustentación explique que la validación de tokens está implementada y probada en `ApiGateway` (KrakenD + servicio de tokens, 168 pruebas de recorrido) y que en el APIM se apagó para integrar.

## 6. Costo del APIM: revíselo hoy

```bash
az apim show -g rodar -n rodar-api-gateway --query "{tier:sku.name, capacidad:sku.capacity}" -o table
```

- **Consumption**: el primer millón de llamadas al mes es gratis. Perfecto.
- **Developer**: unos **50 USD al mes** (se cobra por hora aunque nadie lo use). Con 80 USD de crédito es el mayor riesgo del clúster. Si sale *Developer*, créelo de nuevo en *Consumption*:

```bash
az apim create -g rodar -n rodar-gw --sku-name Consumption --publisher-name Rodar --publisher-email <correo>
```

(La URL cambia a `rodar-gw.azure-api.net` y todos los equipos deben actualizar `GATEWAY_URL`.)

## 7. Colección de pruebas

El X1 §8 pide una colección con el flujo completo: [rodar-cluster.postman_collection.json](rodar-cluster.postman_collection.json) (carpeta 4 = los pasos de la demo, con pruebas automáticas). Cómo usarla: [3-PROBAR-CON-POSTMAN-Y-CURL.md](3-PROBAR-CON-POSTMAN-Y-CURL.md). Los 11 pasos con `curl`: [8-GUION-DEMO.md](8-GUION-DEMO.md).
