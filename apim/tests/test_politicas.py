import json
import unittest
from xml.etree import ElementTree as ET

from apim.generar_politicas import APIM, CATALOGO, fragmento, operacion

JWK = {"kty": "RSA", "alg": "RS256", "kid": "llave-uno", "n": "modulo_publico", "e": "AQAB"}


class TestPoliticas(unittest.TestCase):
    def test_fragmento_usa_solo_claves_publicas_y_soporta_rotacion(self):
        jwks = {"keys": [JWK, {**JWK, "kid": "llave-dos"}]}
        raiz = fragmento(jwks)
        validador = raiz.find("validate-jwt")
        self.assertEqual(validador.get("require-scheme"), "Bearer")
        self.assertEqual(validador.get("require-signed-tokens"), "true")
        self.assertEqual(validador.get("require-expiration-time"), "true")
        self.assertEqual(validador.findtext("issuers/issuer"), "rodar-gateway")
        self.assertEqual(validador.findtext("audiences/audience"), "rodar")
        self.assertEqual([k.attrib for k in validador.findall("issuer-signing-keys/key")],
                         [{"id": k["kid"], "n": k["n"], "e": k["e"]} for k in jwks["keys"]])
        self.assertEqual([x.get("code") for x in raiz.findall("./choose/when/return-response/set-status")],
                         ["401", "403"])

    def test_rechaza_jwks_incorrectos(self):
        for claves in ([], [JWK, JWK], [{**JWK, "d": "privada"}], [{**JWK, "kty": "oct"}],
                       [{**JWK, "n": "<xml>"}]):
            with self.subTest(claves=claves), self.assertRaises(ValueError):
                fragmento({"keys": claves})

    def test_todas_las_operaciones_declaran_sus_scopes_antes_de_heredar(self):
        for ruta in json.loads(CATALOGO.read_text(encoding="utf-8"))["lista"]:
            with self.subTest(metodo=ruta["metodo"], ruta=ruta["publica"]):
                inbound = list(operacion(ruta["metodo"], ruta["publica"]).find("inbound"))
                self.assertEqual([p.tag for p in inbound], ["set-variable", "base"])
                self.assertEqual(inbound[0].attrib, {"name": "rodarScopes", "value": " ".join(ruta["alcances"])})
        with self.assertRaises(ValueError):
            operacion("POST", "/token")

    def test_emision_y_negocio_tienen_politicas_distintas(self):
        tokens = ET.parse(APIM / "policies/operacion-token.xml")
        negocio = ET.parse(APIM / "policies/api-negocio.xml")
        self.assertIsNone(tokens.find("./inbound/include-fragment"))
        self.assertEqual(tokens.find("./inbound/set-header").get("name"), "X-Token-Ingress-Secret")
        self.assertEqual(negocio.find("./inbound/include-fragment").get("fragment-id"), "validar-jwt-rodar")
