# Aplicar políticas de Rodar desde Azure Cloud Shell

El script [`apim/aplicar_politicas.py`](../apim/aplicar_politicas.py) usa la sesión de `az` de Cloud Shell y la API de administración de Azure. No instala dependencias, no se conecta a ACR, no crea APIs ni modifica su backend, suscripción ni políticas globales. Trabaja sobre las **operaciones que ya existen**. Ejecuta primero el plan de solo lectura y, de ser posible, prueba en una revisión no vigente.

## 1. Llevar el script y la clave pública a Cloud Shell

Si ya tienes una copia actualizada del repositorio en Cloud Shell, úsala. Si solo tienes estos cambios en tu equipo, desde la raíz local crea un archivo con lo necesario:

```bash
tar -czf rodar-apim-cli.tar.gz \
  apim/aplicar_politicas.py apim/generar_politicas.py apim/policies \
  gateway/settings/rutas.json
```

Abre **Azure Portal → Cloud Shell → Bash**, sube `rodar-apim-cli.tar.gz` con **Upload** y ejecuta:

```bash
mkdir -p ~/rodar-apim
tar -xzf ~/rodar-apim-cli.tar.gz -C ~/rodar-apim
cd ~/rodar-apim
```

Si el fragmento `validar-jwt-rodar` todavía no existe, sube **solo** `secretos-produccion/jwks.json` y déjalo en `~/jwks.json`. No subas `.env`, `credenciales.json` ni `JWT_PRIVATE_KEY_B64`. Si ya configuraste un fragmento compatible, puedes omitir `--jwks`; si lo incluyes, el script comprueba coincidencia de claves y no rota las existentes.

## 2. Identificar tus APIs

```bash
az account list --query "[].{nombre:name,id:id,activa:isDefault}" -o table
# Solo si la suscripción activa no es la correcta:
# az account set --subscription 'ID-DE-TU-SUSCRIPCION'

RG='GRUPO-DE-RECURSOS-DE-APIM'
APIM='NOMBRE-DEL-SERVICIO-APIM'

az apim api list -g "$RG" --service-name "$APIM" \
  --query "[].{id:name,sufijo:path,nombre:displayName,revision:apiRevision}" -o table
```

Usa la columna `id`, **no** `nombre` ni `sufijo`. Si estás probando una revisión no vigente, usa su identificador con `;rev=N` entre comillas. El grupo es el de **APIM**, no el de Container Apps. Para aplicar cambios necesitas permisos de lectura y escritura de políticas y fragmentos en esa instancia.

## 3. Plan y aplicación

```bash
CRUD='ID-REAL-FLOTA-CRUD'
MID='ID-REAL-FLOTA-MID'

ARGS=(
  --grupo "$RG" --apim "$APIM"
  --api "flota_crud=$CRUD"
  --api "flota_mid=$MID"
  --jwks "$HOME/jwks.json"
)

python3 apim/aplicar_politicas.py "${ARGS[@]}"
```

El plan muestra el método, la URL efectiva, el permiso y el ID de cada operación. Flota debe mostrar **11 operaciones CRUD y 2 MID**. Si ambas están agrupadas en una misma API, usa el mismo ID para `CRUD` y `MID`. No necesitas renombrar `/flota-mid`; el script acepta ese prefijo y deja tus reescrituras intactas.

Si también quieres aplicar la política de `POST /token`, la API de tokens debe existir por separado y tener el Named Value secreto `rodar-token-ingress-secret` configurado. Agrega antes de ejecutar el plan:

```bash
TOKENS='ID-REAL-API-TOKENS'
ARGS+=(--api-tokens "$TOKENS")
```

Esto configura solo la inyección de la cabecera hacia `rodar-tokens`, sin agregar JWT a `/token`. No lee el valor del secreto ni desactiva políticas JWT o de suscripción heredadas. Revisa que esas políticas no bloqueen la emisión.

Si el plan coincide con tus APIs, aplica y vuelve a ejecutar el plan para comprobar que quedó aplicado:

```bash
python3 apim/aplicar_politicas.py "${ARGS[@]}" --aplicar
python3 apim/aplicar_politicas.py "${ARGS[@]}"
```

La aplicación guarda un respaldo local `respaldo-apim-*.json` con permisos privados. Puede contener XML sensible: no lo compartas ni lo subas a Git. El script pone primero el alcance en las operaciones y luego agrega el fragmento en la API. Las escrituras **no son una transacción**: si Azure rechaza una, revisa qué cambió y vuelve a ejecutar el plan. No aplica cambios cuando faltan operaciones, hay coincidencias ambiguas o detecta políticas locales incompatibles con la herencia.

### Si una ruta no coincide con tu APIM

Lista la API correspondiente. Ejemplo para el MID:

```bash
az apim api operation list -g "$RG" --service-name "$APIM" --api-id "$MID" \
  --query "[].{id:name,metodo:method,ruta:urlTemplate}" -o table
```

Si, por ejemplo, el alerta público usa una ruta diferente, asígnalo explícitamente sin cambiar esa ruta:

```bash
ARGS+=(--operacion 'GET /flota/alertas=ID-REAL-OPERACION-ALERTAS')
python3 apim/aplicar_politicas.py "${ARGS[@]}"
```

Si el plan reporta operaciones adicionales, como `/health` u `OPTIONS`, **no uses `--bloquear-extras` si deben seguir accesibles**. Ese flag solo sirve si quieres que los extras queden denegados por la política de la API. Para mantener una ruta pública sepárala en otra API o diseña y prueba una excepción explícita.

### Aplicar también Viajes y Cuentas

Cuando estén publicadas, añade los IDs reales. Usa la misma revisión y vuelve a correr el plan antes de escribir:

```bash
ARGS+=(
  --api 'viajes_crud=ID-REAL-VIAJES-CRUD'
  --api 'viajes_mid=ID-REAL-VIAJES-MID'
  --api 'cuentas_crud=ID-REAL-CUENTAS-CRUD'
  --api 'cuentas_mid=ID-REAL-CUENTAS-MID'
)
python3 apim/aplicar_politicas.py "${ARGS[@]}"
```

Con los seis servicios, el plan abarca las **35 operaciones** de [`rutas.json`](../gateway/settings/rutas.json), con los permisos que aparecen en [la tabla de rutas](rutas.md). Al terminar, verifica token válido, `401` sin token y `403` con token de lectura sobre una escritura según [las pruebas de despliegue](despliegue-azure.md#6-verificar-antes-de-darlo-por-desplegado). Revisa también la política efectiva: una política global o de producto puede alterar `Authorization` antes del fragmento; el script no cambia esos niveles.
