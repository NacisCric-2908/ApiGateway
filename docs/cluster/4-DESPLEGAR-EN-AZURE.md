# 4. Desplegar en Azure sin pasarse de 80 USD

## 4.1 ¿Qué es "desplegar"?

Es poner el programa a correr en la nube para que cualquiera lo llame por internet. Se hace en tres pasos:

```mermaid
flowchart LR
    A["Código en GitHub<br/>(rama main)"] -->|"1. se construye"| B["Imagen Docker<br/>(la caja con el programa)"]
    B -->|"2. se guarda en"| C["Container Registry<br/>(bodega de cajas, ACR)"]
    C -->|"3. se corre en"| D["Container App<br/>(la caja encendida, con URL https)"]
    D -->|"4. Jan la conecta a"| E{{"Gateway (APIM)"}}
```

Los pasos 1 a 3 los puede hacer GitHub solo (eso es el **CD**, *despliegue continuo*), cada vez que se fusiona algo a `main`. El paso 4 lo hace Jan una sola vez por servicio.

## 4.2 Lo que cuesta (y cómo no gastar)

Cada equipo tiene su propia suscripción de estudiante. Precios aproximados (diciembre de 2026); confírmelos en la [calculadora de Azure](https://azure.microsoft.com/pricing/calculator/).

| Recurso | Quién | Costo al mes | Cómo mantenerlo bajo |
|---|---|---|---|
| **API Management (el gateway)** | Jan | **0** en plan *Consumption*; **~50 USD** en *Developer* | Revisar el plan **ya** ([7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) §6). Es el mayor riesgo |
| PostgreSQL Flexible B1ms | Cuentas, Viajes | ~17 USD cada uno (0 si la suscripción trae las 750 h gratis) | Apagarlo cuando nadie lo use |
| Container Registry Basic | uno por equipo | ~5 USD | Borrarlo después de la nota |
| Container Apps | todos | ~0 (hay una cuota gratis grande) | **Réplicas mínimas en 0** |
| Log Analytics (logs) | todos | 0 hasta 5 GB | Ponerle un tope diario |
| Cosmos DB para MongoDB | Flota | ~0 (*serverless* o *free tier*) | No crear más de una cuenta |

**Total del clúster:** entre 15 y 50 USD al mes si se siguen las 4 reglas.

### Las 4 reglas para no quedarse sin crédito

1. **Alerta de presupuesto** (le llega un correo si se está gastando de más). Portal → *Cost Management* → *Budgets* → *Add* → 25 USD mensuales, avisos al 50 % y al 90 %.
2. **Réplicas mínimas en 0** (el servicio se apaga solo si nadie lo usa):
   ```bash
   az containerapp update -n <app> -g <grupo> --min-replicas 0 --max-replicas 1
   ```
   El día de la demo, 30 minutos antes, ponga `--min-replicas 1` en los seis servicios para que no tarden. Al terminar, vuelva a 0.
3. **PostgreSQL apagado** cuando nadie lo usa (cobra aunque no reciba consultas):
   ```bash
   az postgres flexible-server stop  -g <grupo> -n <servidor>
   az postgres flexible-server start -g <grupo> -n <servidor>   # antes de probar
   ```
   Azure lo vuelve a encender solo a los 7 días: hay que volver a apagarlo.
4. **Después de la nota, borrar todo:** `az group delete -n <grupo> --yes`.

Tope de logs (una vez por entorno):

```bash
WS=$(az containerapp env show -n <entorno> -g <grupo> --query properties.appLogsConfiguration.logAnalyticsConfiguration.customerId -o tsv)
az monitor log-analytics workspace update --ids $(az monitor log-analytics workspace list -g <grupo> --query "[?customerId=='$WS'].id" -o tsv) --quota 0.2
```

## 4.3 ¿Dónde se escriben los comandos `az`?

En el **Cloud Shell** del portal de Azure (el ícono `>_` arriba a la derecha): ya tiene `az` instalado y con la sesión iniciada. No hay que instalar nada.

Para saber los nombres de su grupo y de sus apps:

```bash
az group list -o table
az containerapp list -g <grupo> -o table
```

## 4.4 Qué hace cada equipo

### Flota (repos `ApiFlota` y `ApiFlotaMID`)

- **Ya está desplegado y funcionando** por el gateway (`/flota` y `/flota-mid`).
- El código nuevo ya está en `main` (versiones 1.0.1 y 0.2.0). El CD de GitHub necesita unas variables de Azure que **todavía no están configuradas** (`AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `AZURE_RESOURCE_GROUP` y los secretos). Por eso, al fusionar a `main`, el workflow "Despliegue a Azure" sale en rojo en el paso de inicio de sesión **sin tocar nada en Azure**. Cómo configurarlo: `ApiFlota/docs/despliegue-azure.md`.
- Para subir la versión nueva **a mano** (sin CD), desde la carpeta de cada repo en Cloud Shell:
  ```bash
  az acr build -r <registro> -t flota-mid:0.2.0 --target prod .   # construye la imagen en Azure
  az containerapp update -n flota-mid -g <grupo> \
    --image <registro>.azurecr.io/flota-mid:0.2.0 \
    --set-env-vars GATEWAY_URL=https://rodar-api-gateway.azure-api.net
  ```
  (Igual para `flota-crud` con la imagen del CRUD.) Con `CLIENT_ID` vacío el MID no pide token; si lo tiene y `/token` responde 404, sigue sin token.

### Viajes y zonas (repo `JonathanOSC/Viaje-y-Zonas`)

1. Fusionar el [PR #47](https://github.com/JonathanOSC/Viaje-y-Zonas/pull/47) a `develop` y luego `develop` → `main`. El workflow `deploy.yml` despliega solo. **No hay que cambiar variables**: el código ya trae las rutas correctas del gateway.
2. Borrar los viajes basura creados desde el Swagger (fecha de 1972, origen `[180, 90]`). Primero mírelos, después bórrelos:
   ```sql
   SELECT id, usuario_id, vehiculo_id, inicio_en FROM viajes WHERE inicio_en < '2000-01-01';
   DELETE FROM viajes WHERE inicio_en < '2000-01-01';
   ```
   (Conexión: `az postgres flexible-server connect -n <servidor> -u <usuario> -d <base> --interactive`.)
3. Pedirle a Jan que publique `/viajes-mid`.
4. Opcional: que el MID exija la manilla del gateway:
   ```bash
   az containerapp secret set -n viajes-mid -g <grupo> --secrets gateway-secret=<el mismo valor del APIM>
   az containerapp update -n viajes-mid -g <grupo> --set-env-vars VIAJES_MID_GATEWAY_SECRET=secretref:gateway-secret
   ```

### Cuentas (repo `aguapanela-a/Rodar-Cuentas`)

1. Fusionar el [PR #28](https://github.com/aguapanela-a/Rodar-Cuentas/pull/28) a `main`. El workflow `main.yml` despliega los dos Container Apps.
2. Revisar las variables del MID:
   ```bash
   az containerapp show -n api-mid-cuentas -g Rodar_Cuentas_Final \
     --query "properties.template.containers[0].env[].{n:name,v:value}" -o table
   ```
   - `API_VIAJES_GATEWAY` = `https://rodar-api-gateway.azure-api.net/viajes`
   - `API_CUENTAS_URL` = la URL del CRUD de Cuentas
   - `API_SECRET_KEY` = el mismo secreto del CRUD y del gateway
3. Stripe solo con llaves de **prueba** (`sk_test_...`).

### Jan (gateway)

Todo en [7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md).

## 4.5 ¿Quedó bien? Comprobación (solo lecturas)

```bash
G=https://rodar-api-gateway.azure-api.net
curl -s "$G/flota/health"; echo
curl -s "$G/flota-mid/recomendaciones/vehiculo?lat=4.711&lng=-74.0721" | head -c 200; echo
curl -s "$G/viajes/zonas/verificar?lat=4.711&lng=-74.0702"; echo
curl -s "$G/cuentas/usuarios/1000000003/billetera"; echo
curl -s -o /dev/null -w "resumen-gasto: %{http_code}\n" "$G/liquidacion/usuarios/1000000003/resumen-gasto?mes=2026-12"   # 200 tras el PR #28
curl -s -o /dev/null -w "viajes-mid: %{http_code}\n" "$G/viajes-mid/health"                                              # 200 cuando Jan lo publique
```

O en Postman: carpetas 0 a 3 → **Run folder**.

Siguiente: [5-GIT-Y-GITHUB.md](5-GIT-Y-GITHUB.md).
