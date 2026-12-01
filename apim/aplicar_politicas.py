"""Aplica los alcances de Rodar a APIs existentes. Usa la sesión de az de Cloud Shell."""

import argparse
import json
import os
import re
import subprocess
import sys
import tempfile
import time
from dataclasses import dataclass
from pathlib import Path
from urllib.error import HTTPError
from urllib.parse import quote, urlsplit
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

if __package__:
    from .generar_politicas import CATALOGO, SCOPE, fragmento
else:
    from generar_politicas import CATALOGO, SCOPE, fragmento

VERSION = "2024-05-01"
FRAGMENTO = "validar-jwt-rodar"
INGRESO = "rodar-token-ingress-secret"
HERENCIA_SEGURA = {"base", "set-variable", "rewrite-uri", "set-backend-service", "set-header", "set-query-parameter"}


def az(*args):
    return subprocess.check_output(["az", *args, "--only-show-errors", "--output", "tsv"], text=True).strip()


class Arm:
    def __init__(self, suscripcion):
        self.host = az("cloud", "show", "--query", "endpoints.resourceManager").rstrip("/")
        self.token = az("account", "get-access-token", "--subscription", suscripcion,
                        "--resource-type", "arm", "--query", "accessToken")

    def solicitar(self, ruta, metodo="GET", valor=None, etag=None, formato=False, opcional=False):
        if ruta.startswith("/"):
            url = f"{self.host}{ruta}?api-version={VERSION}" + ("&format=xml" if formato else "")
        elif urlsplit(ruta).scheme == "https" and urlsplit(ruta).netloc == urlsplit(self.host).netloc:
            url = ruta  # nextLink proporcionado por ARM
        else:
            raise ValueError("URL ARM no esperada.")
        headers = {"Authorization": f"Bearer {self.token}", "Accept": "application/json"}
        if valor is not None:
            headers["Content-Type"] = "application/json"
            headers["If-Match" if etag else "If-None-Match"] = etag or "*"
        req = Request(url, data=json.dumps(valor).encode() if valor is not None else None,
                      headers=headers, method=metodo)
        try:
            with urlopen(req, timeout=30) as respuesta:
                contenido = respuesta.read()
                return (json.loads(contenido) if contenido else {}), respuesta.headers.get("ETag")
        except HTTPError as e:
            if opcional and e.code == 404:
                return None, None
            # No volcar XML de políticas, valores de cabeceras ni contenido de errores de Azure.
            try:
                codigo = json.load(e)["error"]["code"]
            except (KeyError, ValueError, TypeError):
                codigo = "Error ARM"
            raise ValueError(f"{metodo} {ruta}: HTTP {e.code} ({codigo}).") from None

    def listar(self, ruta):
        while ruta:
            cuerpo, _ = self.solicitar(ruta)
            yield from cuerpo["value"]
            ruta = cuerpo.get("nextLink")


@dataclass
class Cambio:
    ruta: str
    anterior: dict | None
    etag: str | None
    propiedades: dict

    def aplicar(self, arm):
        if self.anterior is not None and not self.etag:
            raise ValueError(f"Falta ETag para actualizar {self.ruta}; no se va a sobrescribir a ciegas.")
        antes, etag = arm.solicitar(self.ruta, formato=True, opcional=True)
        if (antes is None) != (self.anterior is None) or etag != self.etag:
            raise ValueError(f"{self.ruta} cambió tras preparar el plan. Vuelve a ejecutarlo.")
        return arm.solicitar(self.ruta, "PUT", {"properties": self.propiedades}, self.etag)


def analizar(xml):
    return ET.fromstring(xml, parser=ET.XMLParser(target=ET.TreeBuilder(insert_comments=True)))


def xml_de(actual):
    return actual["properties"]["value"] if actual else None


def fusionar(xml, scopes=None):
    """Modifica solo inbound y conserva las demás secciones de la política."""
    raiz = analizar(xml) if xml else ET.fromstring(
        "<policies><inbound><base /></inbound><backend><base /></backend>"
        "<outbound><base /></outbound><on-error><base /></on-error></policies>"
    )
    inbound = raiz.find("inbound")
    if raiz.tag != "policies" or inbound is None:
        raise ValueError("La política existente no tiene <policies><inbound>.")
    bases = inbound.findall("base")
    if len(bases) != 1:
        raise ValueError("Se requiere exactamente un <base /> en inbound. Revisa la herencia existente.")
    base = bases[0]
    hijos = list(inbound)
    if any(isinstance(p.tag, str) and p.tag not in HERENCIA_SEGURA for p in hijos[:hijos.index(base)]):
        raise ValueError("Hay políticas antes de <base /> cuyo orden no se puede cambiar automáticamente.")
    if any(p.tag in {"validate-jwt", "validate-azure-ad-token"}
           or (p.tag == "set-header" and p.get("name", "").lower() in {"authorization", "x-client-id"})
           for p in inbound.iter()):
        raise ValueError("Ya hay autenticación o cambios de identidad en inbound; revisa esa política antes de migrar.")
    inclusiones = [p for p in inbound.iter("include-fragment") if p.get("fragment-id") == FRAGMENTO]
    variables = [p for p in inbound.iter("set-variable") if p.get("name") == "rodarScopes"]
    if scopes is None:
        if variables or len(inclusiones) > 1 or any(p not in hijos for p in inclusiones):
            raise ValueError("El fragmento o rodarScopes ya se usa de forma no esperada en la API.")
        if inclusiones:
            if hijos.index(inclusiones[0]) < hijos.index(base):
                raise ValueError("El fragmento existente debe aparecer después del <base /> de la API.")
            entre = hijos[hijos.index(base) + 1:hijos.index(inclusiones[0])]
            if any(isinstance(p.tag, str) and p.tag not in HERENCIA_SEGURA for p in entre):
                raise ValueError("Hay políticas antes del fragmento que requieren revisar el orden de autenticación.")
            return xml
        nuevo = ET.Element("include-fragment", {"fragment-id": FRAGMENTO})
        posicion = hijos.index(base) + 1
    else:
        if inclusiones or len(variables) > 1 or any(p not in hijos for p in variables):
            raise ValueError("El fragmento o rodarScopes ya se usa de forma no esperada en la operación.")
        valor = " ".join(scopes)
        if variables:
            variable = variables[0]
            if variable.get("value") == valor and hijos.index(variable) < hijos.index(base):
                return xml
            inbound.remove(variable)
        nuevo = ET.Element("set-variable", {"name": "rodarScopes", "value": valor})
        posicion = list(inbound).index(base)
    nuevo.tail = "\n        "
    inbound.insert(posicion, nuevo)
    return ET.tostring(raiz, encoding="unicode")


def normalizar(ruta):
    # APIM admite nombres diferentes para el mismo parámetro de ruta y query en urlTemplate.
    return re.sub(r"\{[^/{}]+\}", "{}", "/" + ruta.split("?", 1)[0].strip("/"))


def publicar(prefijo, plantilla):
    return "/" + "/".join(p.strip("/") for p in (prefijo, plantilla) if p.strip("/"))


def resolver(ruta, api, operaciones, overrides):
    metodo, publica = ruta["metodo"], ruta["publica"]
    clave = f"{metodo} {publica}"
    prefijo = api["properties"]["path"]
    candidatas = [op for op in operaciones if op["properties"]["method"].upper() == metodo]
    if clave in overrides:
        coincidencias = [op for op in candidatas if op["name"] == overrides[clave]]
    else:
        # También permite /flota-mid/alertas → catálogo /flota/alertas, sin cambiar el routing.
        relativa = publica.split("/", 2)[2] if publica.count("/") >= 2 else "/"
        rutas = {normalizar(publica), normalizar(publicar(prefijo, relativa))}
        coincidencias = [op for op in candidatas
                        if normalizar(publicar(prefijo, op["properties"]["urlTemplate"])) in rutas]
    if len(coincidencias) != 1:
        ids = ", ".join(f"{o['name']} ({o['properties']['urlTemplate']})" for o in candidatas) or "ninguna"
        raise ValueError(f"{api['name']}: {clave} no coincide de forma única. "
                         f"Operaciones {metodo}: {ids}. Usa --operacion 'METODO /ruta=id' si procede.")
    return coincidencias[0]


def actualizar_politica(arm, ruta, transformar):
    actual, etag = arm.solicitar(ruta, formato=True, opcional=True)
    try:
        anterior = xml_de(actual)
        nuevo = transformar(anterior)
    except (ValueError, ET.ParseError) as e:
        raise ValueError(f"{ruta}: {e}") from e
    return Cambio(ruta, actual, etag, {"format": "xml", "value": nuevo}) if nuevo != anterior else None


def asignaciones(arg):
    resultado = {}
    for item in arg:
        clave, sep, valor = item.partition("=")
        if not sep or not clave or not valor or clave in resultado:
            raise ValueError(f"Asignación inválida o duplicada: {item!r}.")
        resultado[clave] = valor
    return resultado


def planificar(arm, raiz, servicios, overrides, bloquea_extras):
    catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))["lista"]
    rutas = [r for r in catalogo if r["servicio"] in servicios]
    if set(servicios) - {r["servicio"] for r in rutas}:
        raise ValueError("Hay servicios desconocidos en --api; usa los de rutas.json.")
    if set(overrides) - {f'{r["metodo"]} {r["publica"]}' for r in rutas}:
        raise ValueError("Hay --operacion que no corresponden a los servicios seleccionados.")
    cambios_op, cambios_api = [], []
    for api_id in dict.fromkeys(servicios.values()):
        uri_api = f"{raiz}/apis/{quote(api_id, safe=';=')}"
        api, _ = arm.solicitar(uri_api)
        operaciones = list(arm.listar(f"{uri_api}/operations"))
        seleccionadas = set()
        for r in (r for r in rutas if servicios[r["servicio"]] == api_id):
            op = resolver(r, api, operaciones, overrides)
            if op["name"] in seleccionadas:
                raise ValueError(f"{api_id}: dos rutas del catálogo coinciden con la operación {op['name']}.")
            seleccionadas.add(op["name"])
            scopes = r["alcances"]
            if not scopes or not all(SCOPE.fullmatch(s) for s in scopes):
                raise ValueError(f"Alcances inválidos en {r['metodo']} {r['publica']}.")
            politica = f"{uri_api}/operations/{quote(op['name'], safe='')}/policies/policy"
            cambio = actualizar_politica(arm, politica, lambda xml: fusionar(xml, scopes))
            real = publicar(api["properties"]["path"], op["properties"]["urlTemplate"])
            print(f"  {api_id}: {r['metodo']:6} {real} → {', '.join(scopes)} [{op['name']}]"
                  + (" (sin cambios)" if cambio is None else ""), flush=True)
            if cambio:
                cambios_op.append(cambio)
        extras = set(o["name"] for o in operaciones) - seleccionadas
        if extras and not bloquea_extras:
            raise ValueError(f"{api_id}: operaciones no incluidas: {', '.join(sorted(extras))}. "
                             "Usa --bloquear-extras solo si deben quedar denegadas. No incluyas la API de tokens.")
        for op in operaciones:
            if op["name"] not in extras:
                continue
            ruta_op = publicar(api["properties"]["path"], op["properties"]["urlTemplate"])
            if op["properties"]["method"].upper() == "POST" and normalizar(ruta_op).endswith("/token"):
                raise ValueError(f"{api_id}: /token debe quedar en una API separada, sin validación JWT.")
            uri_op = f"{uri_api}/operations/{quote(op['name'], safe='')}/policies/policy"
            actual, _ = arm.solicitar(uri_op, formato=True, opcional=True)
            if actual:
                inbound = analizar(xml_de(actual)).find("inbound")
                if (inbound is None or inbound.find("base") is None
                        or any(isinstance(p.tag, str) and p.tag != "base" for p in inbound)):
                    raise ValueError(f"{api_id}: {op['name']} tiene inbound incompatible con bloqueo por herencia.")
            print(f"  {api_id}: sin alcance → acceso denegado: {op['properties']['method']} {ruta_op}", flush=True)
        cambio = actualizar_politica(arm, f"{uri_api}/policies/policy", fusionar)
        if cambio:
            cambios_api.append(cambio)
    return cambios_op + cambios_api


def fusionar_token(xml):
    if not xml:
        return (Path(__file__).resolve().parent / "policies/operacion-token.xml").read_text(encoding="utf-8")
    raiz = analizar(xml)
    inbound = raiz.find("inbound")
    if raiz.tag != "policies" or inbound is None or len(inbound.findall("base")) != 1:
        raise ValueError("POST /token debe tener <policies><inbound> con exactamente un <base />.")
    if any(p.tag in {"validate-jwt", "validate-azure-ad-token"}
           or (p.tag == "include-fragment" and p.get("fragment-id") == FRAGMENTO)
           or (p.tag == "set-header" and p.get("name", "").lower() == "authorization")
           for p in inbound.iter()):
        raise ValueError("POST /token no debe validar JWT ni alterar Authorization.")
    cabeceras = [p for p in inbound.iter("set-header") if p.get("name", "").lower() == "x-token-ingress-secret"]
    if len(cabeceras) > 1 or any(p not in list(inbound) for p in cabeceras):
        raise ValueError("POST /token ya cambia X-Token-Ingress-Secret de forma no esperada.")
    valor = "{{" + INGRESO + "}}"
    if cabeceras:
        anterior = cabeceras[0]
        if anterior.get("exists-action") == "override" and (anterior.findtext("value") or "").strip() == valor:
            return xml
        raise ValueError("POST /token ya tiene otro valor de X-Token-Ingress-Secret; no se sobrescribió.")
    ET.SubElement(ET.SubElement(inbound, "set-header",
                  {"name": "X-Token-Ingress-Secret", "exists-action": "override"}), "value").text = valor
    return ET.tostring(raiz, encoding="unicode")


def plan_token(arm, raiz, api_id):
    if not any(v["properties"].get("displayName") == INGRESO and v["properties"].get("secret")
               for v in arm.listar(f"{raiz}/namedValues")):
        raise ValueError(f"Crea el Named Value secreto {INGRESO} antes de configurar POST /token.")
    uri = f"{raiz}/apis/{quote(api_id, safe=';=')}"
    ops = [o for o in arm.listar(f"{uri}/operations")
           if o["properties"]["method"].upper() == "POST" and normalizar(o["properties"]["urlTemplate"]) == "/token"]
    if len(ops) != 1:
        raise ValueError(f"{api_id}: se esperaba una operación POST con plantilla /token.")
    op = ops[0]["name"]
    cambio = actualizar_politica(arm, f"{uri}/operations/{quote(op, safe='')}/policies/policy", fusionar_token)
    print(f"  {api_id}: POST /token → inyección del secreto de ingreso, sin JWT"
          + (" (sin cambios)" if cambio is None else ""), flush=True)
    return cambio


def preparar_fragmento(arm, raiz, jwks):
    ruta = f"{raiz}/policyFragments/{FRAGMENTO}"
    actual, _ = arm.solicitar(ruta, formato=True, opcional=True)
    if actual:
        existente = analizar(xml_de(actual))
        jwt = existente.find("./validate-jwt[@output-token-variable-name='rodarJwt']")
        if (jwt is None or jwt.get("require-scheme") != "Bearer" or jwt.get("require-signed-tokens") != "true"
                or jwt.get("require-expiration-time") != "true" or not jwt.findall("./issuer-signing-keys/key")
                or not any("rodarScopes" in w.get("condition", "") and
                           w.find("./return-response/set-status[@code='403']") is not None
                           for w in existente.findall("./choose/when"))):
            raise ValueError("El fragmento existente no parece compatible. No se sobreescribió.")
        if jwks:
            esperado = fragmento(json.loads(jwks.read_text(encoding="utf-8")))
            xpath = "./validate-jwt/issuer-signing-keys/key"
            campos = ("id", "n", "e")
            def claves(nodo):
                return {tuple(k.get(c) for c in campos) for k in nodo.findall(xpath)}
            if claves(existente) != claves(esperado):
                raise ValueError("Las llaves del JWKS no coinciden con el fragmento existente. No se rota automáticamente.")
        print(f"Fragmento existente: {FRAGMENTO} (sin cambios).")
        return None
    if not jwks:
        raise ValueError(f"No existe {FRAGMENTO}; proporciona --jwks con el JSON público del emisor.")
    xml = fragmento(json.loads(jwks.read_text(encoding="utf-8")))
    print(f"Se creará el fragmento {FRAGMENTO} con el JWKS público indicado.")
    return Cambio(ruta, None, None, {"format": "xml", "value": ET.tostring(xml, encoding="unicode"),
                                     "description": "Valida JWT RS256 y el alcance de cada operación de Rodar."})


def guardar_respaldo(cambios):
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", prefix="respaldo-apim-", suffix=".json",
                                     dir=Path.cwd(), delete=False) as f:
        json.dump([{"ruta": c.ruta, "anterior": c.anterior} for c in cambios], f, ensure_ascii=False, indent=2)
        return f.name


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--grupo", required=True, help="Resource group de APIM, no de Container Apps")
    parser.add_argument("--apim", required=True, help="Nombre del servicio Azure API Management")
    parser.add_argument("--suscripcion", help="ID de suscripción; por defecto, la activa en az")
    parser.add_argument("--api", action="append", default=[], metavar="SERVICIO=API_ID",
                        help="Ejemplo: flota_crud=flota-crud; repite para cada servicio")
    parser.add_argument("--operacion", action="append", default=[], metavar="METODO /RUTA=OP_ID")
    parser.add_argument("--jwks", type=Path, help="Solo JWKS público; crea el fragmento si aún no existe")
    parser.add_argument("--api-tokens", metavar="API_ID", help="Opcional: configura POST /token en una API separada")
    parser.add_argument("--bloquear-extras", action="store_true", help="Acepta bloquear operaciones ajenas al catálogo")
    parser.add_argument("--aplicar", action="store_true", help="Sin este flag el comando es de solo lectura")
    args = parser.parse_args()
    try:
        servicios = asignaciones(args.api)
        if not servicios:
            raise ValueError("Indica al menos una asignación --api SERVICIO=API_ID.")
        if args.api_tokens and args.api_tokens in servicios.values():
            raise ValueError("La API de tokens debe ser distinta de las APIs de negocio.")
        suscripcion = args.suscripcion or az("account", "show", "--query", "id")
        raiz = (f"/subscriptions/{quote(suscripcion, safe='')}/resourceGroups/{quote(args.grupo, safe='')}"
                f"/providers/Microsoft.ApiManagement/service/{quote(args.apim, safe='')}")
        arm = Arm(suscripcion)
        print(f"{'Aplicación' if args.aplicar else 'Plan sin escrituras'}: {args.apim} / {args.grupo} / {suscripcion}")
        comun = preparar_fragmento(arm, raiz, args.jwks)
        politicas = planificar(arm, raiz, servicios, asignaciones(args.operacion), args.bloquear_extras)
        if args.api_tokens:
            token = plan_token(arm, raiz, args.api_tokens)
            if token:
                politicas.insert(0, token)
        cambios = ([comun] if comun else []) + politicas
        print(f"{len(cambios)} cambios preparados.")
        if not args.aplicar or not cambios:
            return
        print("Respaldo local privado de cambios:", guardar_respaldo(cambios), flush=True)
        if comun:
            comun.aplicar(arm)
            for _ in range(30):
                resultado, _ = arm.solicitar(comun.ruta, opcional=True)
                estado = resultado["properties"].get("provisioningState") if resultado else "InProgress"
                if estado in (None, "Succeeded"):
                    break
                if estado in ("Failed", "Canceled"):
                    raise ValueError(f"El fragmento no se creó: {estado}.")
                time.sleep(2)
            else:
                raise ValueError("El fragmento aún no está disponible; vuelve a ejecutar cuando se propague.")
        # Primero scopes en las operaciones; el fragmento se activa en la API al final.
        for c in politicas:
            c.aplicar(arm)
            print(f"Actualizado: {c.ruta.split('/apis/', 1)[-1]}", flush=True)
    except (OSError, ValueError, ET.ParseError, subprocess.CalledProcessError) as e:
        print(f"Error: {e} Si estabas aplicando cambios, comprueba qué se guardó antes de reintentar.", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
