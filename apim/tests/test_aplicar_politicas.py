import io
import json
import unittest
from contextlib import redirect_stdout
from xml.etree import ElementTree as ET

from apim.aplicar_politicas import CATALOGO, Cambio, fusionar, fusionar_token, planificar, resolver


ACTUAL = """<policies>
<inbound><base /><set-header name="X-Gateway-Secret" exists-action="override">
<value>{{FLOTA_GATEWAY_SECRET}}</value></set-header><rewrite-uri template="/flota/alertas" /></inbound>
<backend><base /></backend><outbound><base /><set-header name="X-prueba" /></outbound><on-error><base /></on-error>
</policies>"""


def operacion(id_, metodo, url):
    return {"name": id_, "properties": {"method": metodo, "urlTemplate": url}}


class ArmFalso:
    def __init__(self):
        self.datos = {}
        self.puts = []

    def solicitar(self, ruta, metodo="GET", valor=None, etag=None, formato=False, opcional=False):
        if metodo == "PUT":
            self.puts.append((ruta, valor, etag))
            self.datos[ruta] = (valor, '"etag-nuevo"')
        return self.datos.get(ruta, (None, None))

    def listar(self, ruta):
        return iter(self.datos[ruta][0])


class TestAplicar(unittest.TestCase):
    def test_fusion_conserva_xml_y_es_idempotente(self):
        api = fusionar(ACTUAL)
        raiz = ET.fromstring(api)
        self.assertEqual([p.tag for p in raiz.find("inbound")], ["base", "include-fragment", "set-header", "rewrite-uri"])
        self.assertEqual(raiz.findtext("./inbound/set-header/value"), "{{FLOTA_GATEWAY_SECRET}}")
        self.assertIsNotNone(raiz.find("./outbound/set-header"))
        self.assertEqual(fusionar(api), api)
        op = fusionar(ACTUAL, ["alertas:leer"])
        self.assertEqual(ET.fromstring(op).find("inbound")[0].attrib, {"name": "rodarScopes", "value": "alertas:leer"})
        self.assertEqual(fusionar(op, ["alertas:leer"]), op)

    def test_no_altera_politicas_incompatibles(self):
        for actual in (ACTUAL.replace("<base />", "", 1),
                       ACTUAL.replace("<base />", "<return-response /><base />", 1),
                       ACTUAL.replace("X-Gateway-Secret", "Authorization")):
            with self.subTest(xml=actual), self.assertRaises(ValueError):
                fusionar(actual, ["vehiculos:leer"])

    def test_resuelve_alias_parametros_y_override_sin_confundir_metodos(self):
        mid = {"name": "mid", "properties": {"path": "flota-mid"}}
        ops = [operacion("get-alertas", "GET", "/alertas"), operacion("post-alertas", "POST", "/alertas"),
               operacion("get-vehiculo", "GET", "/vehiculos/{id}?test={test}"),
               operacion("otro", "GET", "/ruta-no-canonica")]
        self.assertEqual(resolver({"metodo": "GET", "publica": "/flota/alertas"}, mid, ops, {})["name"], "get-alertas")
        self.assertEqual(resolver({"metodo": "GET", "publica": "/flota/vehiculos/{vehiculo_id}"}, mid, ops, {})["name"],
                         "get-vehiculo")
        self.assertEqual(resolver({"metodo": "GET", "publica": "/flota/alertas"}, mid, ops,
                                  {"GET /flota/alertas": "otro"})["name"], "otro")
        with self.assertRaises(ValueError):
            resolver({"metodo": "GET", "publica": "/flota/alertas"}, mid, ops,
                     {"GET /flota/alertas": "post-alertas"})

    def test_plan_prepara_operaciones_antes_de_api_y_detecta_extras(self):
        arm = ArmFalso()
        arm.datos["/arm/apis/mid"] = ({"name": "mid", "properties": {"path": "flota-mid"}}, None)
        rutas = "/arm/apis/mid/operations"
        ops = [operacion("recomendaciones", "GET", "/recomendaciones/vehiculo"),
               operacion("alertas", "GET", "/alertas")]
        arm.datos[rutas] = (ops, None)
        cambios = planificar(arm, "/arm", {"flota_mid": "mid"}, {}, False)
        self.assertEqual([c.ruta for c in cambios], [
            f"{rutas}/recomendaciones/policies/policy", f"{rutas}/alertas/policies/policy", "/arm/apis/mid/policies/policy",
        ])
        self.assertEqual(arm.puts, [])
        arm.datos[rutas] = (ops + [operacion("token", "POST", "/token")], None)
        with self.assertRaises(ValueError):
            planificar(arm, "/arm", {"flota_mid": "mid"}, {}, False)
        with self.assertRaises(ValueError):
            planificar(arm, "/arm", {"flota_mid": "mid"}, {}, True)
        self.assertEqual(arm.puts, [])

    def test_actualizacion_no_pisa_cambios_concurrentes(self):
        arm = ArmFalso()
        anterior = {"properties": {"format": "xml", "value": ACTUAL}}
        arm.datos["/policy"] = (anterior, '"distinto"')
        cambio = Cambio("/policy", anterior, '"original"', {"format": "xml", "value": fusionar(ACTUAL)})
        with self.assertRaises(ValueError):
            cambio.aplicar(arm)
        self.assertEqual(arm.puts, [])
        arm.datos["/policy"] = (anterior, '"original"')
        cambio.aplicar(arm)
        self.assertEqual(arm.puts, [("/policy", {"properties": cambio.propiedades}, '"original"')])

    def test_token_inyecta_solo_el_secreto_de_ingreso(self):
        politica = fusionar_token(ACTUAL)
        raiz = ET.fromstring(politica)
        self.assertEqual(raiz.findtext("./inbound/set-header[@name='X-Token-Ingress-Secret']/value"),
                         "{{rodar-token-ingress-secret}}")
        self.assertIsNone(raiz.find("./inbound/validate-jwt"))
        self.assertEqual(fusionar_token(politica), politica)

    def test_plan_para_las_35_operaciones_con_apis_separadas(self):
        catalogo = json.loads(CATALOGO.read_text(encoding="utf-8"))["lista"]
        arm = ArmFalso()
        servicios = {}
        for i, r in enumerate(catalogo):
            servicio = r["servicio"]
            grupo, tipo = servicio.split("_")
            api_id = f"api-{servicio}"
            servicios[servicio] = api_id
            prefijo = grupo if tipo == "crud" else f"{grupo}-mid"
            uri = f"/arm/apis/{api_id}"
            arm.datos[uri] = ({"name": api_id, "properties": {"path": prefijo}}, None)
            relativa = r["publica"][len(grupo) + 1:] or "/"
            arm.datos.setdefault(f"{uri}/operations", ([], None))[0].append(operacion(str(i), r["metodo"], relativa))
        with redirect_stdout(io.StringIO()):
            cambios = planificar(arm, "/arm", servicios, {}, False)
        self.assertEqual(len(cambios), len(catalogo) + len(servicios))
        por_id = {i: " ".join(r["alcances"]) for i, r in enumerate(catalogo)}
        for cambio in cambios[:len(catalogo)]:
            id_ = int(cambio.ruta.split("/operations/")[1].split("/")[0])
            self.assertEqual(ET.fromstring(cambio.propiedades["value"]).find("./inbound/set-variable").get("value"),
                             por_id[id_])
