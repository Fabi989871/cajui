import unittest
from types import SimpleNamespace

from integracoes import FonteDadosAPI, IntegracaoDesligada, RedatorIA, Salesforce


class Resp:
    def __init__(self, status, dados=None):
        self.status_code, self._dados = status, dados
        self.content = b"x" if dados is not None else b""
    def json(self): return self._dados
    def raise_for_status(self):
        if self.status_code >= 400: raise RuntimeError(f"HTTP {self.status_code}")


class SessaoFalsa:
    """Sessão HTTP falsa com respostas em fila."""
    def __init__(self, *respostas): self.respostas, self.chamadas = list(respostas), []
    def _r(self, *a, **k): self.chamadas.append((a, k)); return self.respostas.pop(0)
    get = post = _r
    def request(self, metodo, url, **k): return self._r(metodo, url, **k)


class TestFonteDados(unittest.TestCase):
    def test_traduz_resposta_e_usa_cache(self):
        s = SessaoFalsa(Resp(200, {"setor": "Varejo", "funcionarios": 120, "atualizado_em": "2026-11-01",
                                   "contatos": [{"nome": "Ana Lima", "cargo": "Gerente de RH", "email": "ana@x.com.br"}]}))
        f = FonteDadosAPI("https://api.exemplo", "t", sessao=s)
        d = f.buscar("12.345.678/0001-90")
        self.assertEqual(d["porte"], "Média (50-299)")
        self.assertEqual(d["decisor_nome"], "Ana Lima")
        f.buscar("12345678000190")
        self.assertEqual(len(s.chamadas), 1)

    def test_nao_encontrado(self):
        f = FonteDadosAPI("https://api.exemplo", "t", sessao=SessaoFalsa(Resp(404)))
        self.assertIsNone(f.buscar("12345678000190"))

    def test_sem_chave_fica_desligada(self):
        with self.assertRaises(IntegracaoDesligada):
            FonteDadosAPI()


class TestTrava(unittest.TestCase):
    def test_trava_ignora_chaves(self):
        
        import os
        from unittest import mock
        from integracoes import config
        chaves = {k: "x" for k in ["FONTE_DADOS_URL", "FONTE_DADOS_TOKEN", "ANTHROPIC_API_KEY",
                                   "SF_DOMINIO", "SF_CLIENT_ID", "SF_CLIENT_SECRET"]}
        with mock.patch.dict(os.environ, chaves):
            self.assertFalse(config.MODO_REAL_LIBERADO)
            self.assertFalse(any(config.status().values()))
            for criar in (FonteDadosAPI, RedatorIA, Salesforce):
                with self.assertRaises(IntegracaoDesligada):
                    criar()


class TestIA(unittest.TestCase):
    def _cliente(self, texto):
        return SimpleNamespace(messages=SimpleNamespace(create=lambda **k: SimpleNamespace(content=[SimpleNamespace(text=texto)])))

    def test_frase_boa_passa(self):
        ia = RedatorIA(cliente=self._cliente("Com 3 lojas novas em Recife, benefícios flexíveis ajudam a manter o time engajado."))
        self.assertIsNotNone(ia.frase_unica({"empresa": "Rede X"}, "Inauguramos 3 lojas novas em Recife"))

    def test_numero_inventado_e_barrado(self):
        ia = RedatorIA(cliente=self._cliente("Vocês cresceram 40% este ano, parabéns!"))
        self.assertIsNone(ia.frase_unica({"empresa": "Rede X"}, "Somos uma rede de varejo em Recife"))

    def test_promessa_e_barrada(self):
        self.assertFalse(RedatorIA.aprovada("Garantimos desconto no primeiro mês.", "texto"))


class TestSalesforce(unittest.TestCase):
    def _sf(self, *respostas):
        token = Resp(200, {"access_token": "tok", "instance_url": "https://caju.my.salesforce.com"})
        return Salesforce("caju.my.salesforce.com", "id", "segredo", sessao=SessaoFalsa(token, *respostas))

    def test_upsert_cria(self):
        sf = self._sf(Resp(201, {"id": "00Q1", "success": True, "created": True}))
        self.assertEqual(sf.upsert_lead("12345678000190", {"Company": "X"}), ("Criado", "00Q1"))

    def test_upsert_atualiza(self):
        sf = self._sf(Resp(200, {"id": "00Q1", "success": True, "created": False}))
        self.assertEqual(sf.upsert_lead("12345678000190", {"Company": "X"})[0], "Atualizado")

    def test_cnpj_duplicado_no_salesforce(self):
        sf = self._sf(Resp(300, {}))
        with self.assertRaises(ValueError):
            sf.upsert_lead("12345678000190", {"Company": "X"})

    def test_token_vencido_entra_de_novo(self):
        novo = Resp(200, {"access_token": "tok2"})
        sf = self._sf(Resp(401, {}), novo, Resp(201, {"id": "00Q2", "created": True}))
        self.assertEqual(sf.upsert_lead("12345678000190", {})[0], "Criado")

    def test_lote_com_um_erro(self):
        sf = self._sf(Resp(200, [{"success": True, "created": True}, {"success": False, "errors": [{"message": "Campo obrigatório"}]}]))
        r = sf.upsert_lote([{"CNPJ__c": "1"}, {"CNPJ__c": "2"}])
        self.assertEqual([x["Resultado"] for x in r], ["Criado", "Erro"])


if __name__ == "__main__":
    unittest.main()
