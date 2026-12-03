# Rodar explicado fácil: empiece aquí

Para probar el APIM con las rutas verificadas el 3 de diciembre de 2026, consulta el [README de Azure API Management y su colección de Postman](../apim/README.md).

Esta carpeta explica **todo el clúster Rodar** (los tres equipos, el gateway y cómo se conectan) con palabras sencillas. No hace falta saber nada antes. Lea en orden; cada archivo se entiende solo.

> Estado al **2 de diciembre de 2026**. Todo lo que dice "funciona" se probó contra lo que está desplegado en Azure (solo con consultas que no cambian datos).

## El proyecto en 30 segundos

Rodar es una app de **alquiler de patinetas y bicicletas en Bogotá**. Tres equipos construyeron una parte cada uno:

| Equipo | Qué guarda | Con qué |
|---|---|---|
| **Flota** | Los vehículos: dónde están, cuánta batería tienen, si están libres | Python + FastAPI + MongoDB |
| **Viajes y zonas** | Los viajes (inicio, fin, minutos) y las zonas del mapa (prohibidas, con recargo, de parqueo) | Python + FastAPI + PostgreSQL/PostGIS |
| **Cuentas** | Los usuarios, su plata (billetera) y los cobros | Java + Spring Boot + PostgreSQL |

Y en la puerta de todo hay un **gateway** (Azure API Management): la única dirección que se usa para llamar a cualquier equipo.

```
https://rodar-api-gateway.azure-api.net
```

## ¿Qué leo?

| # | Archivo | Qué aprende | ¿Para quién? |
|---|---|---|---|
| 1 | [1-QUE-ES-ESTO.md](1-QUE-ES-ESTO.md) | Qué es un CRUD, un MID, un gateway, un contrato… con dibujos y ejemplos de la vida real | Todos, **primero** |
| 2 | [2-COMO-SE-CONECTA.md](2-COMO-SE-CONECTA.md) | El mapa de rutas, los diagramas y cómo viaja una petición | Todos |
| 3 | [3-PROBAR-CON-POSTMAN-Y-CURL.md](3-PROBAR-CON-POSTMAN-Y-CURL.md) | Cómo llamar a las APIs de verdad, paso a paso, con Postman y con `curl` | Todos |
| — | [rodar-cluster.postman_collection.json](rodar-cluster.postman_collection.json) | La colección de Postman lista para importar | Todos |
| 4 | [4-DESPLEGAR-EN-AZURE.md](4-DESPLEGAR-EN-AZURE.md) | Cómo publicar cada servicio sin gastar más de 80 USD | Quien despliega en cada equipo |
| 5 | [5-GIT-Y-GITHUB.md](5-GIT-Y-GITHUB.md) | Ramas, commits, pull requests, forks y cómo llega el código a Azure | Todos |
| 6 | [6-PREGUNTAS-DEL-PROFE.md](6-PREGUNTAS-DEL-PROFE.md) | Preguntas que puede hacer el profesor, con la respuesta corta | Todos, **antes de exponer** |
| 7 | [7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md) | Lo que falta en el gateway y cómo hacerlo | Jan (líder del gateway) |
| 8 | [8-GUION-DEMO.md](8-GUION-DEMO.md) | Los 11 pasos de la demostración, con lo que debe salir en cada uno | Quien presenta |
| 9 | [9-QUE-SE-ARREGLO-Y-QUE-FALTA.md](9-QUE-SE-ARREGLO-Y-QUE-FALTA.md) | Por qué no funcionaba, qué se corrigió y la lista de tareas pendientes | Todos |

## Lo que falta para que todo funcione (resumen)

1. **Cuentas** fusiona su [PR #28](https://github.com/aguapanela-a/Rodar-Cuentas/pull/28) (arregla los errores 500 del cobro).
2. **Viajes y zonas** fusiona su [PR #47](https://github.com/JonathanOSC/Viaje-y-Zonas/pull/47) y lo pasa a `main` (arregla las rutas y el token).
3. **Jan** publica `/viajes-mid` en el gateway ([7-PARA-JAN-GATEWAY.md](7-PARA-JAN-GATEWAY.md)).
4. **Flota** ya está listo (todo fusionado a `main`).

Detalle y casillas para marcar: [9-QUE-SE-ARREGLO-Y-QUE-FALTA.md](9-QUE-SE-ARREGLO-Y-QUE-FALTA.md).
