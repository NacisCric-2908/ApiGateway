# Operar el emisor y APIM

## Agregar o cambiar un consumidor

1. Actualiza [`clientes.catalogo.json`](../clientes.catalogo.json) y ejecuta `make docs`. **El catálogo no es el registro en ejecución.**
2. Para un cliente nuevo genera su contraseña y hash con `make cliente ID=lector-flota ALCANCES=vehiculos:leer`. También puedes usar `docker run --rm rodar-tokens:local python -m app.cli cliente lector-flota --alcances vehiculos:leer`. Hazlo en una terminal privada: imprime el secreto una vez.
3. Agrega el objeto `ENTRADA` a la lista `CLIENTES_JSON` existente, sin borrar los otros elementos. Para cambiar permisos sin cambiar contraseña, edita solo `alcances` en la entrada correspondiente. Para desactivar una cuenta, elimina su entrada.
4. Actualiza `clientes-json` en Container Apps y reinicia la revisión activa o despliega una nueva. APIM no se modifica si siguen siendo válidos la llave de firma y los scopes de las operaciones. Los JWT ya emitidos no se consultan contra el registro: mantienen sus permisos hasta su expiración.

Si aún tienes los secretos generados por la arquitectura anterior y quieres conservar a los consumidores, reutiliza el `CLIENTES_JSON` y la privada **del mismo entorno**. Deriva el JWKS con `python -m app.cli jwks` dentro de la imagen, pasando `JWT_PRIVATE_KEY_B64` como variable. Genera un `TOKEN_INGRESS_SECRET` nuevo e independiente, por ejemplo con `python3 -c 'import secrets; print(secrets.token_urlsafe(32))'` desde una terminal privada. No uses la contraseña de Flota para autenticar APIM ante el emisor.

## Rotar la llave de firma sin interrumpir a los consumidores

1. Genera un nuevo par en un espacio privado (`make claves` imprime **también la privada**). No vuelvas a ejecutar la inicialización de todos los clientes para rotar solo la llave.
2. Combina las claves **públicas** vieja y nueva en un JWKS `{"keys":[...,...]}`. Genera el XML con `python3 apim/generar_politicas.py fragmento <jwks-combinado.json>`, actualiza `validar-jwt-rodar` y espera a que la política se propague antes de cambiar el emisor.
3. Cambia `jwt-private-key` en Container Apps y reinicia/despliega la revisión. Verifica que su JWKS ya muestra el nuevo `kid` y que APIM acepta tokens nuevos.
4. Cuando haya pasado al menos el TTL máximo de los tokens anteriores **desde que dejó de firmar la última réplica antigua**, retira la pública vieja del fragmento. El JWKS que sirve el emisor contiene solo su llave activa; el solapamiento se configura en APIM.

Si la privada se compromete, elimina la pública anterior de APIM tan pronto como puedas y coordina el cambio del emisor. Los tokens antiguos dejarán de funcionar.

## Mantener el contrato de las operaciones

[`gateway/settings/rutas.json`](../gateway/settings/rutas.json) documenta servicio, ruta pública, ruta del backend, permiso y parámetros esperados. Si una API cambia, coordina el contrato, ejecuta `make docs` y aplica la operación con su política en APIM. Agregar una entrada al JSON **no publica** la API. Las operaciones de una API protegida deben heredar el fragmento y definir `rodarScopes` antes de `<base />`. Comprueba la política efectiva en APIM y prueba un caso autorizado, otro sin token y otro con permiso insuficiente.

Ver [red, límites, diagnóstico y pruebas en Azure](despliegue-azure.md).
