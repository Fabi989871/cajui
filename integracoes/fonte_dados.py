"""Cliente da fonte de dados (enriquecimento por CNPJ)."""
import time

import requests

from .config import exigir


class FonteDadosAPI:
    def __init__(self, url_base: str | None = None, token: str | None = None, sessao=None, tentativas: int = 3):
        if url_base and token:
            self.url_base, self.token = url_base.rstrip("/"), token
        else:
            cfg = exigir("FONTE_DADOS_URL", "FONTE_DADOS_TOKEN")
            self.url_base, self.token = cfg["FONTE_DADOS_URL"].rstrip("/"), cfg["FONTE_DADOS_TOKEN"]
        self.sessao = sessao or requests.Session()
        self.tentativas = tentativas
        self._cache: dict[str, dict | None] = {}

    def buscar(self, cnpj: str) -> dict | None:
        """Retorna os dados no formato da Base_Mercado, ou None."""
        cnpj = "".join(c for c in str(cnpj) if c.isdigit())
        if len(cnpj) != 14:
            return None
        if cnpj in self._cache:
            return self._cache[cnpj]
        for tentativa in range(self.tentativas):
            r = self.sessao.get(f"{self.url_base}/empresas/{cnpj}",
                                headers={"Authorization": f"Bearer {self.token}"}, timeout=15)
            if r.status_code == 404:
                self._cache[cnpj] = None
                return None
            if r.status_code == 429 or r.status_code >= 500:
                time.sleep(2 ** tentativa)
                continue
            r.raise_for_status()
            dados = self.traduzir(r.json(), cnpj)
            self._cache[cnpj] = dados
            return dados
        raise RuntimeError("Fonte de dados indisponível depois de várias tentativas")

    @staticmethod
    def traduzir(resp: dict, cnpj: str) -> dict:
        """Mapeia a resposta do fornecedor para os campos do motor."""
        decisor = (resp.get("contatos") or [{}])[0]
        func = int(resp.get("funcionarios") or 0)
        return {
            "cnpj": cnpj,
            "setor": resp.get("setor", ""),
            "n_funcionarios": func,
            "porte": "Pequena (5-49)" if func < 50 else "Média (50-299)" if func < 300 else "Grande (300+)",
            "decisor_nome": decisor.get("nome", ""),
            "decisor_cargo": decisor.get("cargo", ""),
            "email": decisor.get("email", ""),
            "telefone": decisor.get("telefone", ""),
            "linkedin": decisor.get("linkedin", ""),
            "atualizado_em": resp.get("atualizado_em"),
        }
