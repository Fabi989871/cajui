"""Cliente do Salesforce: OAuth client credentials, upsert de Leads por CNPJ e leitura de resultados.

Requer um External Client App com Client Credentials Flow e o campo CNPJ__c como External ID único no Lead.
"""
import requests

from .config import exigir, segredo


class Salesforce:
    def __init__(self, dominio: str | None = None, client_id: str | None = None, client_secret: str | None = None,
                 versao: str | None = None, sessao=None):
        if not (dominio and client_id and client_secret):
            cfg = exigir("SF_DOMINIO", "SF_CLIENT_ID", "SF_CLIENT_SECRET")
            dominio, client_id, client_secret = cfg["SF_DOMINIO"], cfg["SF_CLIENT_ID"], cfg["SF_CLIENT_SECRET"]
        self.base = "https://" + dominio.replace("https://", "").rstrip("/")
        self.client_id, self.client_secret = client_id, client_secret
        self.versao = versao or segredo("SF_VERSAO_API") or "v62.0"
        self.sessao = sessao or requests.Session()
        self.token = None

    def entrar(self) -> None:
        r = self.sessao.post(f"{self.base}/services/oauth2/token", timeout=20, data={
            "grant_type": "client_credentials", "client_id": self.client_id, "client_secret": self.client_secret})
        r.raise_for_status()
        dados = r.json()
        self.token = dados["access_token"]
        self.base = dados.get("instance_url", self.base)

    def _chamar(self, metodo: str, caminho: str, **kw):
        if not self.token:
            self.entrar()
        for _ in range(2):
            r = self.sessao.request(metodo, f"{self.base}/services/data/{self.versao}{caminho}", timeout=30,
                                    headers={"Authorization": f"Bearer {self.token}", "Content-Type": "application/json"}, **kw)
            if r.status_code != 401:
                return r
            self.entrar()
        return r

    def upsert_lead(self, cnpj: str, campos: dict) -> tuple[str, str]:
        """Upsert de um Lead pelo CNPJ."""
        r = self._chamar("PATCH", f"/sobjects/Lead/CNPJ__c/{cnpj}", json=campos)
        if r.status_code == 300:
            raise ValueError(f"CNPJ {cnpj} aparece em mais de um Lead: resolver a duplicata no Salesforce")
        if r.status_code == 404:
            raise ValueError("O campo CNPJ__c não existe ou não é External ID")
        r.raise_for_status()
        dados = r.json() if r.content else {}
        return ("Criado" if r.status_code == 201 or dados.get("created") else "Atualizado", dados.get("id", ""))

    def upsert_lote(self, registros: list[dict]) -> list[dict]:
        """Upsert em lote via sObject Collections (até 200 por chamada)."""
        resultados = []
        for i in range(0, len(registros), 200):
            corpo = {"allOrNone": False, "records": [{"attributes": {"type": "Lead"}, **reg} for reg in registros[i:i + 200]]}
            r = self._chamar("PATCH", "/composite/sobjects/Lead/CNPJ__c", json=corpo)
            r.raise_for_status()
            for reg, res in zip(registros[i:i + 200], r.json()):
                resultados.append({"CNPJ": reg.get("CNPJ__c"),
                                   "Resultado": "Erro" if not res.get("success") else ("Criado" if res.get("created") else "Atualizado"),
                                   "Detalhe": "; ".join(e.get("message", "") for e in res.get("errors", []))})
        return resultados

    def resultados(self, desde_dias: int = 28) -> list[dict]:
        """Resultados de abordagem registrados nos Leads."""
        soql = ("SELECT CNPJ__c, Resultado_Abordagem__c FROM Lead "
                f"WHERE Resultado_Abordagem__c != null AND LastModifiedDate = LAST_N_DAYS:{int(desde_dias)}")
        r = self._chamar("GET", "/query", params={"q": soql})
        r.raise_for_status()
        dados, linhas = r.json(), []
        while True:
            linhas += [{"cnpj": x["CNPJ__c"], "resultado": x["Resultado_Abordagem__c"]} for x in dados["records"]]
            if dados.get("done", True):
                return linhas
            r = self.sessao.get(self.base + dados["nextRecordsUrl"], timeout=30, headers={"Authorization": f"Bearer {self.token}"})
            r.raise_for_status()
            dados = r.json()
