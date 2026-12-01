# Consumir las APIs de Rodar

Pide al equipo del gateway la URL de **APIM**, el endpoint público de tokens (normalmente `/token`) y tu `client_id` y `client_secret`. No llames al backend de tokens o a los CRUD directamente. Las rutas de [`rutas.md`](rutas.md) son el contrato de referencia; confirma los prefijos disponibles en tu instancia.

## 1. Pedir un token

Usa OAuth2 `client_credentials` desde un servidor o MID:

```bash
read -rsp 'Client secret: ' CLIENT_SECRET; echo
printf '%s' "$CLIENT_SECRET" | curl -fsS "$GATEWAY/token" \
  --data 'grant_type=client_credentials&client_id=mid-flota&scope=zonas%3Aleer' \
  --data-urlencode 'client_secret@-'
unset CLIENT_SECRET
```

La respuesta incluye `access_token`, `token_type: Bearer`, `expires_in: 300` (valor por defecto en segundos) y `scope`. Si omites `scope`, recibes todos los autorizados para tu cuenta. Para pedir varios, sepáralos con espacios y codifica el formulario. También puedes usar HTTP Basic con `client_id` como usuario y `client_secret` como contraseña en vez de enviarlos en el formulario.

Guarda el token temporalmente en memoria y reutilízalo hasta poco antes de su expiración. No incluyas el secreto ni el token en URLs, logs o código. Este flujo identifica a la **aplicación**, no a un usuario final; no pongas el `client_secret` en un frontend.

## 2. Llamar a una operación

```bash
curl -H "Authorization: Bearer $TOKEN" \
  "$GATEWAY/viajes/zonas/verificar?lat=4.711&lng=-74.0721"
```

APIM verifica el token RS256, su emisor (`rodar-gateway`), audiencia (`rodar`), vencimiento y alcance. La autorización depende del token **concreto**: si pediste solo lectura, no sirve para escritura aunque tu cuenta pudiera solicitar también ese permiso. No envíes `X-Gateway-Secret`, `X-Client-Id` ni `X-Token-Ingress-Secret`; los saltos internos los manejan.

| Estado | Qué significa |
| --- | --- |
| `400 invalid_scope` en `/token` | Algún alcance solicitado no está asignado al cliente. |
| `401 invalid_client` en `/token` | Las credenciales del cliente faltan o son incorrectas. |
| `401` en negocio | Falta el Bearer o no pasó la validación; si APIM exige suscripción, comprueba también esa clave. |
| `403` en negocio | El token no concede el alcance de la operación. |
| `429` | Se superó un límite, si hay una política configurada. |

Puedes importar [la colección de Postman](rodar-gateway.postman_collection.json), configurar `baseUrl`, `clientId` y el secreto mediante un entorno privado, y ejecutar primero «Pedir token». Si el endpoint real usa otro sufijo, ajusta esa petición. No sincronices ni exportes las credenciales ni el token.
