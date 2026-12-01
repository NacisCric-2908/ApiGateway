# Gateway del clúster Rodar

**Decisión:** APIM es la entrada de los consumidores. `rodar-tokens` emite JWT RS256 mediante OAuth2 `client_credentials`; APIM los verifica con las claves públicas y aplica el alcance de cada operación. Los backends no necesitan la llave de firma.

| Responsable | Qué mantiene |
| --- | --- |
| Equipo del gateway | Host público, políticas de APIM, catálogo, secretos del emisor y entrega segura de credenciales. |
| Equipo de cada backend | Rutas y verificación de `X-Gateway-Secret`, además de las restricciones de red acordadas. |
| Equipos consumidores | Guardar `client_secret` en su servidor, reutilizar tokens y usar el host de APIM. |

**URL pública:** pendiente de completar con el dominio de APIM. **Contacto responsable:** pendiente de completar.

Se conserva la comunicación interna MID → su propio CRUD donde ya funciona. Para llamadas entre grupos se usa APIM con una identidad de servicio y el alcance correspondiente. `client_credentials` no autentica usuarios finales; no se deben poner estas credenciales en un frontend o app móvil.

Ver [despliegue](docs/despliegue-azure.md), [consumo](docs/consumo.md) y [operación](docs/operacion.md).
