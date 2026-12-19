# CajuÍ · Prospecção

Ferramenta de pré-vendas que transforma a lista bruta de empresas em uma fila priorizada para o SDR:
limpa e deduplica a lista, enriquece por CNPJ, calcula potencial e prontidão do dado, prepara mensagens,
Raio-X de benefícios e cadência, e envia os leads aprovados ao Salesforce.

## Duas versões

- **`index.html`**: versão web, abre direto no navegador e é publicada pelo GitHub Pages.
- **`app.py`**: versão em Python (Streamlit), com o mesmo motor de regras.

## Rodar a versão Streamlit localmente

Requer Python 3.10 ou mais novo.

```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS / Linux
source .venv/bin/activate

pip install -r requirements.txt
streamlit run app.py
```

O app abre em http://localhost:8501.

## Estrutura

| Arquivo | Conteúdo |
|---|---|
| `app.py` | Interface (Streamlit) |
| `motor.py` | Regras de limpeza, notas, mensagens, cadência, aprendizado e PDF do Raio-X |
| `integracoes/` | Clientes da fonte de dados, da IA e do Salesforce |
| `tests/` | Testes das integrações (`python -m unittest discover tests`) |
| `Base_Prospeccao.xlsx` | Lista da semana |
| `Planilha_Teste.xlsx` | Planilha para testar a importação |

## Integrações

As integrações ficam desligadas por `MODO_REAL_LIBERADO = False` em `integracoes/config.py`.
Com a trava desligada, cada integração passa a funcionar quando as credenciais existem em
`.streamlit/secrets.toml` (modelo em `.streamlit/secrets.toml.example`). O arquivo de credenciais
não deve ser versionado.

## Publicar a versão web (GitHub Pages)

Em **Settings → Pages**, escolha a branch `main` e a pasta `/ (root)`. O site fica em `https://<usuario>.github.io/<repositorio>/`.

## Deploy no Streamlit Community Cloud

1. Suba o conteúdo desta pasta para um repositório no GitHub.
2. Em share.streamlit.io, clique em **Create app** e selecione o repositório, a branch `main` e o arquivo `app.py`.
3. Repositórios privados geram apps privados; para liberar o acesso, use **Settings → Sharing**.
