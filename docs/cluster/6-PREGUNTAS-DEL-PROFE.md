# 6. Preguntas que puede hacer el profe (con la respuesta corta)

Léalas en voz alta con el equipo. Si una respuesta no la entiende, búsquela en [1-QUE-ES-ESTO.md](1-QUE-ES-ESTO.md) o [2-COMO-SE-CONECTA.md](2-COMO-SE-CONECTA.md).

## Arquitectura

**¿Qué es un CRUD y qué es un MID? ¿Por qué separarlos?**
El CRUD solo guarda y entrega datos de una cosa (vehículos, viajes, usuarios). El MID tiene las reglas de negocio y combina varios servicios (iniciar un viaje necesita saldo, vehículo y viaje). Separarlos permite cambiar las reglas sin tocar la base de datos, y probarlas por aparte.

**¿Para qué sirve el gateway?**
Es la única puerta de entrada: una sola URL, cada equipo con su prefijo (`/flota`, `/viajes`, `/cuentas`…). Reparte las peticiones, le agrega a cada una el secreto `X-Gateway-Secret` para que los servicios sepan que vienen de él, y es el lugar donde se validarían tokens y permisos.

**¿Qué gateway usan?**
Azure API Management (`https://rodar-api-gateway.azure-api.net`), administrado por Jan. Además, el equipo de Flota construyó un gateway alternativo con KrakenD y un servicio de tokens propio (repo `ApiGateway`), con 30 pruebas de tokens y 168 de recorrido.

**¿Por qué un MID llama a otro equipo por el gateway y no directo?**
Lo pide el enunciado: cada equipo solo conoce la URL del gateway y el contrato del otro, no sus direcciones internas. Así un equipo puede mover o cambiar su servicio sin romper a los demás. Dentro del mismo equipo (MID → su propio CRUD) sí se permite ir directo, con el secreto del CRUD.

**¿Qué es la arquitectura hexagonal (MID de Flota)?**
El centro (las reglas: puntaje, prioridad de alertas) no sabe nada de HTTP ni de bases de datos. Habla con el exterior por **puertos** (interfaces) y los **adaptadores** los implementan (HTTP en producción, falsos en las pruebas). Así las reglas se prueban sin red.

**¿Por qué tecnologías distintas?**
Es un requisito: Cuentas usa Java + Spring Boot; Flota y Viajes usan Python + FastAPI. Se entienden porque todos hablan HTTP + JSON con contratos OpenAPI y el mismo formato de error.

## Datos

**¿Por qué MongoDB en Flota?**
Por lo geoespacial: índice `2dsphere`, búsqueda por cercanía (`$geoNear`) y "punto dentro de polígono" (`$geoIntersects`) contra las 20 localidades de Bogotá. Y el vehículo es un documento simple.

**¿Por qué PostgreSQL con PostGIS en Viajes?**
Para las zonas: "¿este punto cae dentro de esta zona?" con `ST_Covers`, y relaciones claras entre viajes.

**¿Por qué PostgreSQL en Cuentas?**
Es plata: necesita transacciones (que un débito y el cambio de saldo pasen juntos o no pasen) y consistencia.

**¿Cómo identifican a cada cosa?**
Usuario = cédula (`1000000003`), viaje = número entero, vehículo = `veh-0001`, zona = texto (`zona-recargo-oriente`).

**¿Latitud o longitud primero?**
En GeoJSON, MongoDB y PostGIS, **longitud primero**: `[-74.07, 4.71]`. En la URL van separadas: `lat=4.71&lng=-74.07`.

## Reglas de negocio y casos difíciles

**¿Cómo evitan que dos personas tomen el mismo vehículo al mismo tiempo?**
Flota cambia el estado con **una sola operación atómica** en MongoDB (`find_one_and_update` con la condición `estado = disponible`). Si llegan dos a la vez, solo una gana; la otra recibe `409 vehiculo_no_disponible`.

**¿Qué pasa si se aparta el vehículo pero falla crear el viaje?**
El MID de Viajes **deshace** lo que hizo: libera el vehículo (lo vuelve a poner `disponible`). Eso se llama *compensación*. Luego responde 500 o 503.

**¿Qué pasa si Cuentas está caído al finalizar un viaje?**
El viaje se cierra igual, el vehículo se libera y la respuesta es `200` con `liquidacion.estado = pendiente` y una advertencia. No se pierde el viaje; el cobro queda pendiente.

**¿Cómo evitan cobrar dos veces el mismo viaje?**
El débito lleva `referencia = id del viaje`. Antes de cobrar, el MID de Cuentas revisa si ya existe un débito con esa referencia. Y finalizar dos veces da `409 viaje_no_finalizable`.

**¿Cómo se calcula la tarifa?**
`1000 + 350 × minutos`; +20 % si termina en zona de recargo; −50 % de la tarifa base en el primer viaje. Ejemplo: primer viaje de 10 minutos en zona de recargo = 4500 + 900 − 2250 = **3150 COP**.

**¿Qué pasa si el usuario no tiene saldo?**
Al iniciar: `409 saldo_insuficiente` y el vehículo sigue libre. Al finalizar sin saldo suficiente: el cobro queda **pendiente**, y con un cobro pendiente no puede iniciar otro viaje (`409 liquidacion_pendiente`).

**¿Cómo funciona la recomendación de vehículos?**
Busca vehículos `disponible` a 500 m o menos, con batería ≥ 25 %, que no estén en zona prohibida (le pregunta a Viajes y zonas por el gateway). Los ordena por `puntaje = distancia − batería × 2` (más bajo es mejor) y devuelve los 3 mejores. Si Viajes y zonas no responde: `503`.

**¿Y las alertas?**
Una alerta por cada problema: batería < 15 %, en zona prohibida o más de 2 h sin actualizar. Prioridad alta si batería < 10 % o zona prohibida. Si Viajes y zonas no responde, igual muestra las de batería y tiempo, con la advertencia `zonas_no_verificadas` (se *degrada* en vez de fallar).

**¿Por qué 409 y no 400?**
`400` = usted mandó algo mal escrito (falta un campo, una coordenada inválida). `409` = lo que mandó está bien, pero choca con el estado actual (vehículo ocupado, sin saldo, viaje ya terminado).

## Seguridad

**¿Cómo evitan que alguien se salte el gateway?**
Cada servicio rechaza con `401` toda petición que no traiga la cabecera `X-Gateway-Secret` con el valor correcto. Solo el gateway la conoce y la agrega; si un cliente la manda, el gateway la reemplaza.

**¿Y los tokens y alcances (scopes)?**
Están **diseñados e implementados** en el repo `ApiGateway`: OAuth2 *client credentials*, JWT firmado con RS256, alcances como `vehiculos:leer` o `zonas:leer`, `401` sin token y `403` sin el alcance. En el APIM del clúster **se apagaron** para poder integrar a tiempo. Los MID de Flota y de Viajes funcionan con y sin token; encenderlo es configuración, no código ([7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) §5). Hay que decirlo con honestidad si preguntan.

**¿Dónde están las contraseñas?**
Nunca en el código ni en GitHub: en los *secretos* de los Container Apps y de GitHub Actions. En los repos solo hay ejemplos (`.env.example`).

## Contratos y APIs de terceros

**¿Qué es el contrato OpenAPI y para qué sirve?**
Es el "menú" formal de la API: rutas, datos de entrada y salida, errores. Con él otro equipo programa sin preguntar, Postman importa las rutas y el APIM publica la API. FastAPI lo genera solo (en 3.1); para el APIM se convirtió a 3.0.3 (`docs/openapi-3.0.3.json`).

**¿Cómo cambian el contrato sin romper a otros?**
Versionado semántico: agregar algo opcional sube la versión menor; quitar o renombrar sube la mayor y se avisa antes.

**¿Qué APIs de terceros usan y qué pasa si fallan?**

| Equipo | Tercero | Para qué | Si falla |
|---|---|---|---|
| Flota | Open-Meteo | Clima donde está el vehículo | Último dato guardado (hasta 3 h) o `503` |
| Flota | Nominatim (OpenStreetMap) | Dirección del vehículo | Último dato guardado o la localidad |
| Viajes | Nominatim | Dirección legible del destino del viaje | El viaje termina igual, con la advertencia `direccion_no_disponible` |
| Cuentas | Stripe (modo de prueba) | Recargar la billetera | El cobro de viajes no depende de Stripe |

Todos tienen tiempo máximo de espera, reintentos limitados y caché. Nominatim permite 1 petición por segundo: se respeta.

## Calidad, despliegue y costos

**¿Cómo prueban?**
Pruebas automáticas en Docker: Flota CRUD 150 (contra un MongoDB real), MID Flota 150, Viajes 88, Cuentas 58, gateway 198. Corren en cada pull request (CI). Además, la colección de Postman prueba todo el clúster en Azure.

**¿Cómo llega el código a Azure?**
Rama → pull request a `develop` (pruebas en verde) → pull request a `main` → GitHub Actions construye la imagen Docker y la despliega en Azure Container Apps (CD).

**¿Cuánto cuesta y cómo lo controlan?**
Entre 15 y 50 USD al mes para todo el clúster: Container Apps con mínimo 0 réplicas (se apagan si nadie los usa), bases de datos pequeñas que se apagan, APIM en plan *Consumption* y alertas de presupuesto. Detalle: [4-DESPLEGAR-EN-AZURE.md](4-DESPLEGAR-EN-AZURE.md).

**¿Por qué la primera petición es lenta?**
Arranque en frío: con 0 réplicas mínimas el servicio está apagado y la primera llamada lo enciende (10 a 25 s). Es el precio de no pagar cuando nadie lo usa. Para la demo se sube a 1 réplica.

## Sobre el trabajo en equipo

**¿Cómo se coordinaron tres equipos?**
Contratos OpenAPI publicados, un formato de error común, datos semilla compartidos (los mismos usuarios, vehículos y zonas en todos los servicios), un grupo de chat y pull requests entre repos (incluidos *forks* para proponer arreglos a otros equipos).

**¿Qué fue lo más difícil?**
La integración: cada servicio funcionaba solo, pero juntos fallaban por rutas mal armadas detrás del gateway, un token que el APIM no emite y errores 500 mal manejados en Cuentas. Está todo en [9-QUE-SE-ARREGLO-Y-QUE-FALTA.md](9-QUE-SE-ARREGLO-Y-QUE-FALTA.md).

Siguiente: [7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) (solo Jan) o [8-GUION-DEMO.md](8-GUION-DEMO.md).
