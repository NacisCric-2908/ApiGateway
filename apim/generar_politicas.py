"""Prepara XML para pegar en el portal de APIM. No accede a Azure."""

import argparse
import json
import re
from pathlib import Path
from xml.etree import ElementTree as ET

APIM = Path(__file__).resolve().parent
CATALOGO = APIM.parent / "gateway/settings/rutas.json"
BASE64URL = re.compile(r"[A-Za-z0-9_-]+")
SCOPE = re.compile(r"[a-z][a-z0-9_-]*:[a-z][a-z0-9_-]*")


def fragmento(jwks: dict) -> ET.Element:
    claves = jwks.get("keys") if isinstance(jwks, dict) else None
    if not isinstance(claves, list) or not claves:
        raise ValueError("El JWKS debe contener al menos una clave pública RSA.")
    raiz = ET.parse(APIM / "policies/validar-jwt-rodar.xml").getroot()
    destino = raiz.find("./validate-jwt/issuer-signing-keys")
    destino.clear()
    ids = set()
    for clave in claves:
        if not isinstance(clave, dict) or clave.get("kty") != "RSA" or clave.get("alg", "RS256") != "RS256":
            raise ValueError("Solo se aceptan claves públicas RSA para RS256.")
        if {"d", "p", "q", "dp", "dq", "qi", "oth"} & clave.keys():
            raise ValueError("No use un JWKS con material privado.")
        valores = [clave.get(campo) for campo in ("kid", "n", "e")]
        if not all(isinstance(v, str) and BASE64URL.fullmatch(v) for v in valores):
            raise ValueError("El JWKS debe incluir kid, n y e en el formato generado por Rodar.")
        kid, n, e = valores
        if kid in ids:
            raise ValueError("El JWKS contiene un kid repetido.")
        ids.add(kid)
        ET.SubElement(destino, "key", {"id": kid, "n": n, "e": e})
    return raiz


def operacion(metodo: str, ruta: str) -> ET.Element:
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))["lista"]
    coincidencias = [r for r in catalogo if r["metodo"] == metodo.upper() and r["publica"] == ruta]
    if len(coincidencias) != 1:
        raise ValueError(f"No hay una operación única en el catálogo para {metodo.upper()} {ruta}.")
    scopes = coincidencias[0]["alcances"]
    if not scopes or not all(SCOPE.fullmatch(s) for s in scopes):
        raise ValueError("La operación no tiene una lista válida de scopes.")

    raiz = ET.Element("policies")
    inbound = ET.SubElement(raiz, "inbound")
    ET.SubElement(inbound, "set-variable", name="rodarScopes", value=" ".join(scopes))
    ET.SubElement(inbound, "base")
    for seccion in ("backend", "outbound", "on-error"):
        ET.SubElement(ET.SubElement(raiz, seccion), "base")
    return raiz


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="tipo", required=True)
    jwt = sub.add_parser("fragmento", help="Genera el fragmento validar-jwt-rodar")
    jwt.add_argument("jwks", type=Path)
    op = sub.add_parser("operacion", help="Genera la política de una operación del catálogo")
    op.add_argument("metodo")
    op.add_argument("ruta", help="Ruta pública del catálogo; use la plantilla si tiene {parámetros}")
    args = parser.parse_args()
    try:
        xml = (fragmento(json.loads(args.jwks.read_text(encoding="utf-8"))) if args.tipo == "fragmento"
               else operacion(args.metodo, args.ruta))
    except (ValueError, OSError) as e:
        parser.error(str(e))
    ET.indent(xml, space="    ")
    print(ET.tostring(xml, encoding="unicode"))


if __name__ == "__main__":
    main()
