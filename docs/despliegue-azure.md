# Desplegar Rodar con APIM, sin Azure CLI

Este flujo **no sustituye tus APIs Flota CRUD/MID ni reprovisiona APIM**. Conserva el `FLOTA_GATEWAY_SECRET` existente. Solo publicas la imagen del emisor en tu Azure Container Registry (ACR), creas `rodar-tokens` y añades las políticas.

## 1. Generar la llave y las credenciales de Azure

Desde la raíz, con Docker iniciado:

```bash
bash scripts/03-secretos-produccion.sh
```

El script construye `rodar-tokens:local` para Linux amd64 y ejecuta el CLI de `tokens/`. **No inicia sesión en Azure ni publica secretos.** No sobrescribe archivos de producción existentes. Si ya tienes credenciales distribuidas, conserva tu `CLIENTES_JSON` y no regeneres todo: sigue la [guía de operación](operacion.md).

| Archivo generado | Contenido y uso |
| --- | --- |
| `secretos-produccion/.env` | `JWT_PRIVATE_KEY_B64` y `CLIENTES_JSON` para Container Apps; `TOKEN_INGRESS_SECRET` para Container Apps y APIM. También contiene `JWKS_JSON` por compatibilidad; no lo necesitas como variable en Azure. |
| `secretos-produccion/jwks.json` | Parte pública RSA que usará APIM. No contiene la llave privada. |
| `secretos-produccion/credenciales.json` | Un `client_secret` por consumidor; entrega a cada equipo **solo el suyo**. No distribuyas la cuenta `administrador` a las aplicaciones. |

**¿De dónde sale `JWT_PRIVATE_KEY_B64`?** `tokens/app/claves.py` pide a la biblioteca criptográfica que genere un par RSA de 2048 bits usando el azar del sistema. Serializa la privada como PEM PKCS#8, luego la codifica en Base64 para guardarla en una línea. Base64 **no cifra**. Copia a Azure exactamente lo que sigue al primer `=` de `JWT_PRIVATE_KEY_B64=…`, incluyendo el padding `=` final si lo hay; no copies el nombre ni insertes saltos de línea. No se descarga de Azure, no se inventa y no es el secreto de Flota.

**¿Cómo sabes que es correcta?** Deriva la pública de nuevo y compárala; este comando no imprime la privada. `diff` sin salida y código 0 significa que coinciden:

```bash
set -o pipefail
docker run --rm --platform linux/amd64 --env-file secretos-produccion/.env \
  rodar-tokens:local python -m app.cli jwks \
  | diff - secretos-produccion/jwks.json
```

Al arrancar, FastAPI también comprueba que pueda cargar la llave y que sea RSA de al menos 2048 bits. Una cadena corrupta impide el arranque; una **llave válida pero diferente** arranca y publica otro `kid`, pero APIM rechazará lo firmado por ella. Guarda `.env` y `credenciales.json` en un gestor de secretos; no compartas sus contenidos en chats o logs.

## 2. Publicar manualmente en tu ACR

1. En **Azure Portal → Container registries → tu registro → Overview**, copia el **Login server** exacto, sin `https://`.
2. Para no habilitar el usuario administrador del registro, en **Repository permissions → Tokens**, crea un token de ACR con scope map limitado al repositorio `rodar-tokens` y acciones `content/read` y `content/write`. Genera una contraseña con caducidad. Este token es para Docker, **no** es el JWT de Rodar.
3. Desde Bash, usa la contraseña cuando `docker login` la pida:

   ```bash
   ACR='tu-login-server.azurecr.io'
   USUARIO_ACR='nombre-del-token-de-acr'
   VERSION='1.0.0'
   docker login "$ACR" --username "$USUARIO_ACR"
   docker tag rodar-tokens:local "$ACR/rodar-tokens:$VERSION"
   docker push "$ACR/rodar-tokens:$VERSION"
   docker logout "$ACR"
   ```

   Si ya tienes credenciales autorizadas para hacer `push`, puedes usarlas en vez de crear un token. Confirma la etiqueta en **Repositories → rodar-tokens**. Usa una etiqueta nueva por release.

   Si prefieres la imagen de Actions, descarga el artefacto `rodar-tokens`, extrae `rodar-tokens.tar.gz` y carga con `docker load -i rodar-tokens.tar.gz`. Usa el tag que muestra `docker load` en lugar de `rodar-tokens:local` al etiquetar. El pipeline solo prepara la imagen tras un PR fusionado a `main` o una ejecución manual en `main`.

## 3. Desplegar la Container App desde el portal

El login anterior permite a **tu Docker subir**. Aparte, Azure necesita permiso para **descargar** la imagen.

1. Crea o reutiliza una **Managed Identity** asignada por el usuario. En **ACR → Access control (IAM)**, dale `AcrPull` en modo RBAC clásico, o `Container Registry Repository Reader` para `rodar-tokens` si tu ACR usa RBAC+ABAC. El registro debe admitir autenticación con audiencia ARM para el pull mediante identidad. Si no tienes permisos para asignar el rol, pídelo al administrador.
2. En **Container Apps → Create**, usa el mismo entorno y región que tus APIs, con nombre `rodar-tokens`, y una sola revisión activa. Puedes empezar con la imagen quickstart de Azure **sin ingress** si el asistente no permite seleccionar identidad y secretos al crear. En ese caso, agrega la identidad en **Identity → User assigned** y selecciona luego la imagen privada desde **Containers → Edit and deploy**.
3. En **Settings → Secrets**, crea estos secretos. Pega solo el valor; para `CLIENTES_JSON` quita las comillas simples externas del `.env`, preservando todo el JSON interior.

   | Nombre del secreto | Origen |
   | --- | --- |
   | `jwt-private-key` | `JWT_PRIVATE_KEY_B64` |
   | `clientes-json` | `CLIENTES_JSON` |
   | `token-ingress-secret` | `TOKEN_INGRESS_SECRET` |

4. En la revisión del contenedor selecciona ACR, **Managed identity**, tu identidad y la imagen `rodar-tokens:<versión>`. Usa **0.25 vCPU / 0.5 GiB**, escalado **1–2** para las pruebas y, si configuras una sonda de disponibilidad, HTTP `GET /health`, puerto `8000`. No sobrescribas el comando de arranque. Crea las variables:

   | Variable | Tipo | Valor / referencia |
   | --- | --- | --- |
   | `JWT_PRIVATE_KEY_B64` | Secret reference | `jwt-private-key` |
   | `CLIENTES_JSON` | Secret reference | `clientes-json` |
   | `TOKEN_INGRESS_SECRET` | Secret reference | `token-ingress-secret` |
   | `JWT_ISSUER` | Manual | `rodar-gateway` |
   | `JWT_AUDIENCE` | Manual | `rodar` |
   | `TOKEN_TTL_S` | Manual | `300` |
   | `LOG_LEVEL` | Manual | `INFO` |

5. Cuando la revisión real esté sana, habilita **HTTP ingress**, target port **8000**, **Allow insecure connections: No**. El endpoint que usarás en APIM es `https://<FQDN>`, **sin `:8000`**. Elige la conectividad:
   - Si APIM puede alcanzar un origen privado, usa esa red y DNS privados. **Limited to Container Apps Environment** normalmente solo admite llamadas desde el mismo entorno, no desde un APIM administrado en otra red. Para APIM con integración a una VNet y un **entorno interno**, la app suele requerir **Accepting traffic from anywhere** para exponerse al balanceador **privado** del entorno. Confirma que tu SKU, red y DNS soportan el recorrido.
   - Si tu entorno y APIM requieren por ahora un origen público, usa **Accepting traffic from anywhere**, mantén el secreto de ingreso y limita los orígenes permitidos a la salida de tu APIM si tu red/SKU ofrece una IP de salida conocida. El secreto evita que una petición directa pueda recibir tokens, pero **no es un firewall**. No desactives TLS ni la validación de certificados para resolver errores de conectividad.

6. En **Overview**, copia el FQDN de la app. Si puedes acceder al origen desde tu red: `curl -fsS "$TOKENS_URL/health"` devuelve `{"estado":"ok"}`. `curl -fsS "$TOKENS_URL/.well-known/jwks.json"` debe mostrar el mismo `kid`, `n` y `e` de tu `jwks.json`. Si el origen es privado, verifica desde una red con acceso o añade temporalmente la operación JWKS en APIM. Si actualizas un secreto, reinicia las réplicas de la revisión activa o crea una revisión nueva para que la variable de entorno lo recoja.

[`infra/app.bicep`](../infra/app.bicep) es una alternativa declarativa al paso del portal. Reutiliza el ID de entorno y el de identidad, recibe la imagen ya publicada y no toca APIM, ACR ni Flota. No usar modo completo ni borrar recursos del grupo para retirar una instalación anterior.

## 4. Exponer la emisión por APIM

1. **APIM → Named values → Add**: crea `rodar-token-ingress-secret` de tipo **Secret** (o referencia a Key Vault) con el valor `TOKEN_INGRESS_SECRET`. **No** es `FLOTA_GATEWAY_SECRET`.
2. **APIM → APIs → Add API → HTTP**: nombre `rodar-tokens`, backend HTTPS `https://<FQDN de rodar-tokens>`, sufijo vacío si está disponible y **Subscription required** desactivado para este flujo. Crea la operación `POST /token`. Si el sufijo raíz está ocupado, usa por ejemplo `/auth` con operación `/token`, y comunica a todos que el endpoint público es `/auth/token`. El backend sigue recibiendo `/token`; compruébalo en la prueba efectiva.
3. En **Design → POST /token → Inbound processing → Code editor**, integra [`apim/policies/operacion-token.xml`](../apim/policies/operacion-token.xml). Sobrescribe `X-Token-Ingress-Secret` con el Named Value; no copies su contenido directamente al XML.
4. No uses `validate-jwt` en esta API. Mantén el formulario URL-encoded y `Authorization: Basic` intactos. Revisa la **política efectiva** para comprobar que ninguna política global o de producto exige un JWT, borra la cabecera Basic, transforma el cuerpo, cachea la respuesta ni convierte errores del emisor. Opcional: publica `GET /.well-known/jwks.json`. APIM no lo necesita con una clave estática. No publiques los endpoints de documentación del backend.

## 5. Proteger Flota con el JWT

Si las operaciones ya existen, puedes **aplicar todos sus scopes juntos** con [Azure Cloud Shell](apim-cloud-shell.md), sin editar XML por operación. Los pasos siguientes son la alternativa manual.

1. Prepara el fragmento con tu clave **pública**:

   ```bash
   python3 apim/generar_politicas.py fragmento secretos-produccion/jwks.json
   ```

   En **APIM → Policy fragments → Add**, crea `validar-jwt-rodar` y pega la salida XML. No pegues la plantilla con `REEMPLAZAR_*`. No uses el JWKS como `openid-config`: el emisor solo implementa JWKS, no descubrimiento OIDC. Si cambias `JWT_ISSUER` o `JWT_AUDIENCE`, cambia también los valores del fragmento.
2. Haz la prueba en una revisión o entorno seguro. En **Flota CRUD → All operations → Inbound**, incorpora esta línea **después de `<base />` y antes del reenvío**, conservando el resto. Repite para Flota MID cuando sus operaciones estén listas:

   ```xml
   <include-fragment fragment-id="validar-jwt-rodar" />
   ```

   Referencia: [`api-negocio.xml`](../apim/policies/api-negocio.xml). Mantén `X-Gateway-Secret` en `override` y su Named Value `FLOTA_GATEWAY_SECRET` como ya lo tienes. Si quieres autenticar **solo** el piloto sin bloquear el resto, crea una API/revisión de prueba; activar el fragmento en el nivel de la API hace que toda operación que lo herede pero no declare alcance devuelva `403` con JWT válido.
3. Genera el XML de cada operación. Selecciona las operaciones correspondientes en **Design**, y añade `set-variable` **antes de `<base />`** en inbound. `<base />` ejecuta entonces el fragmento heredado, que ya puede leer el alcance. Conserva reescrituras, backend, otras secciones y políticas personalizadas:

   ```bash
   python3 apim/generar_politicas.py operacion GET /flota/vehiculos
   python3 apim/generar_politicas.py operacion POST /flota/vehiculos
   python3 apim/generar_politicas.py operacion GET '/flota/vehiculos/{vehiculo_id}'
   ```

   Usa las rutas de [`rutas.md`](rutas.md) como entrada del generador, aunque los sufijos públicos de tu APIM difieran. Por ejemplo, el catálogo dice `/flota/recomendaciones/vehiculo`, pero si hoy publicas `/flota-mid/recomendaciones/vehiculo`, pega esa política en tu operación existente. Verifica el caso de alertas: el MID espera `/flota/alertas`. No necesitas unificar prefijos para habilitar JWT.
4. Revisa **Calculate effective policy** para cada operación. Una operación que omita `<base />` o que reenvíe/termine la petición antes de heredar políticas **no queda protegida** por este fragmento. No borres `Authorization` en una política anterior al fragmento. Si quieres que los consumidores usen únicamente el JWT, desactiva `Subscription required` también en las APIs de negocio; si no, distribuye su clave de suscripción como credencial separada. Coordina el cambio antes de activar la revisión.

El fragmento valida firma RSA, expiración, emisor y audiencia; después exige `RS256`, verifica que `sub` y `client_id` coincidan y compara alcances completos (p. ej. `vehiculos:leer`, no una subcadena). Replica la regla «cualquiera de los alcances declarados». Si pasa, sobrescribe `X-Client-Id` y elimina el Bearer antes de enviar la petición a Flota. El emisor solo otorga permisos; **APIM decide si habilitan cada operación**.

## 6. Verificar antes de darlo por desplegado

En Bash, con la contraseña de `mid-viajes` tomada de `credenciales.json`:

```bash
GATEWAY='https://tu-apim.azure-api.net'
TOKEN_URL="$GATEWAY/token"
VEHICULOS="$GATEWAY/flota/vehiculos"

read -rsp 'Client secret de mid-viajes: ' CLIENT_SECRET; echo
TOKEN=$(printf '%s' "$CLIENT_SECRET" | curl -fsS "$TOKEN_URL" \
  --data 'grant_type=client_credentials&client_id=mid-viajes&scope=vehiculos%3Aleer' \
  --data-urlencode 'client_secret@-' \
  | python3 -c 'import json,sys; print(json.load(sys.stdin)["access_token"])')
unset CLIENT_SECRET

curl -i -H "Authorization: Bearer $TOKEN" "$VEHICULOS?tamano=2"   # 200 si el backend está sano
curl -i "$VEHICULOS"                                             # 401
curl -i -H 'Authorization: Bearer token-invalido' "$VEHICULOS"    # 401
```

En una revisión de prueba sin acceso a datos reales, prueba también `POST /flota/vehiculos` con el token de solo lectura y un cuerpo `{}`: debe dar `403` de APIM **antes** de alcanzar el backend. Pasados cinco minutos el GET con ese mismo token debe dar `401`. Ejecuta `unset TOKEN` al acabar. Prueba también Basic si lo usa algún MID: `curl --user mid-viajes "$TOKEN_URL" --data 'grant_type=client_credentials&scope=vehiculos%3Aleer'` pide la contraseña, pero muestra el JWT; ejecuta solo en una terminal privada.

| Prueba | Resultado esperado |
| --- | --- |
| `POST /token` por APIM con credenciales incorrectas | `401 invalid_client` del emisor. |
| `POST /token` con credenciales correctas y alcance no concedido | `400 invalid_scope`. |
| `POST /token` directo al FQDN, sin cabecera de ingreso | Si el origen es accesible, `403 access_denied`; si está aislado, bloqueo de red. |
| Lectura con un token de desarrollo contra Azure | `401` si usaste distintas llaves. |
| Acceso directo al backend sin `X-Gateway-Secret` | Rechazo por red o por el backend. |
| Petición autorizada con consulta `tamano=2` | APIM entrega la consulta que espera el backend. |

**Dónde mirar si falla:** `404` en `/token` suele ser sufijo/operación; `403 access_denied` en `/token` suele ser el secreto de ingreso; `401` en una API de negocio puede ser clave de suscripción, validación JWT (`n/e`, emisor, audiencia, TTL) o rechazo de Flota por su propio secreto. `403` de negocio con token válido apunta a `scope` o al `set-variable` mal colocado. Para `5xx`, comprueba la revisión y los logs de Container Apps, DNS/TLS y la conectividad de APIM con el origen. Usa diagnósticos sin capturar `Authorization`, `X-Token-Ingress-Secret`, `X-Gateway-Secret` ni cuerpos de `/token` (peticiones **y** respuestas).

## 7. Políticas adicionales y cierre de la migración

- **Límites:** añade un límite antes de reenviar `/token` para proteger el cálculo de hashes. En los SKU que soportan [`rate-limit-by-key`](https://learn.microsoft.com/azure/api-management/rate-limit-by-key-policy), puedes partir de `<rate-limit-by-key calls="10" renewal-period="1" counter-key="@(&quot;rodar-token:&quot; + context.Request.IpAddress)" />`. Si tras medir necesitas aproximar el resto de los límites históricos, usa contadores distintos: otro de `50` por segundo con clave fija `rodar-token-total`; en las APIs de negocio, `500` por IP con prefijo `rodar-negocio:` y `2000` con clave fija `rodar-negocio-total`, siempre con `renewal-period="1"`. Compartir la misma clave entre APIs comparte el contador en el mismo gateway. Los límites son aproximados y no se agregan entre gateways; ajusta los valores a tu carga. **Consumption** no soporta esta política; usa un control compatible en tu arquitectura. `rate-limit` normal solo cuenta llamadas con suscripción. `gateway/settings/limites.json` no se aplica automáticamente.
- **Compatibilidad:** APIM no replica automáticamente la lista de parámetros permitidos, límites ni timeouts de KrakenD. Usa `query` y `timeout` del catálogo como referencia si necesitas implementar el mismo contrato. Si usas `rewrite-uri`, comprueba `copy-unmatched-params` para no perder parámetros opcionales; si exiges allowlist, configúrala por operación. Ajusta `forward-request` según tus latencias y evita reintentos automáticos de escrituras sin idempotencia. Si quieres mapear indisponibilidad a `503`, configura `on-error` de forma explícita sin enmascarar los `401/403/404`.
- **Red y secretos:** mantén los CRUD/MID privados o limitados a APIM siempre que se pueda, aunque ya verifiquen `X-Gateway-Secret`. Los MID que llaman a otro grupo deben usar la URL pública de APIM y una cuenta de servicio de Rodar. No hace falta cambiar las llamadas internas MID → su propio CRUD.
- **Corte:** cuando todos consuman APIM y funcionen las pruebas, retira manualmente el tráfico y el recurso `rodar-gateway` de KrakenD **si existía**. El nuevo Bicep es incremental y no lo elimina automáticamente.

Referencias de Azure: [publicación en ACR con token limitado al repositorio](https://learn.microsoft.com/azure/container-registry/container-registry-token-based-repository-permissions), [pull por identidad administrada](https://learn.microsoft.com/azure/container-apps/managed-identity-image-pull), [ingress de Container Apps](https://learn.microsoft.com/azure/container-apps/ingress-overview), [`validate-jwt`](https://learn.microsoft.com/azure/api-management/validate-jwt-policy) y [fragmentos de políticas](https://learn.microsoft.com/azure/api-management/policy-fragments).
