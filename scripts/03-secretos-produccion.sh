#!/usr/bin/env bash
# Genera secretos locales para APIM y el emisor; no inicia sesión ni publica nada.
set -euo pipefail
umask 077

RAIZ="$(cd "$(dirname "$0")/.." && pwd)"
SALIDA="$RAIZ/secretos-produccion"
IMAGEN="${IMAGEN_TOKENS:-rodar-tokens:local}"

if [[ -e "$SALIDA/.env" || -e "$SALIDA/credenciales.json" || -e "$SALIDA/jwks.json" ]]; then
  echo "Ya existen archivos en secretos-produccion/. No se regeneró nada." >&2
  exit 1
fi

mkdir -p "$SALIDA"
chmod 700 "$SALIDA"
docker build --platform linux/amd64 --target prod --tag "$IMAGEN" "$RAIZ/tokens"
docker run --rm --platform linux/amd64 --user "$(id -u):$(id -g)" \
  -v "$RAIZ/clientes.catalogo.json:/catalogo.json:ro" -v "$SALIDA:/salida" "$IMAGEN" \
  python -m app.cli inicializar --catalogo /catalogo.json --solo-tokens --secreto-ingreso \
    --salida-env /salida/.env --salida-credenciales /salida/credenciales.json --salida-jwks /salida/jwks.json

echo "Guarda .env y credenciales.json en un gestor de secretos. Solo jwks.json es público."
