# Lab05 — SQLite Index Lab

**PUC Minas — Laboratório de Experimentação de Software.** Estudo do SQLite real em execução local, com dados sintéticos; comparação com/sem índice secundário.

A entrega reúne o **relatório no modelo do professor** (não um artigo científico), um **dashboard Streamlit** para explorar os dados, scripts reproduzíveis e registros brutos. A ampliação complementa a busca pontual original com seletividade de intervalos, inserções e armazenamento.

**Dashboard online:** [Acessar o SQLite Index Lab](https://indexsql-puc.streamlit.app/)

## Perguntas e respostas observadas

| RQ | Pergunta | Resultado do benchmark local |
|---|---|---|
| RQ1 | Busca pontual acelera? | 2,103 ms sem índice versus 0,006355 ms com; ~330,9× (21/11/2026) |
| RQ2 | A seletividade muda o efeito? | 0,1%: 52,7× mais rápido; 1%: 8,4×; 10%: diferença pequena; 50%: ~3,5× mais lento; 100%: ~5,6× mais lento (28/11/2026) |
| RQ3 | Quanto custam inserções? | 1,167 ms sem versus 1,312 ms com, por lote de 150 inserções incluindo COMMIT; +12,4% |
| RQ4 | Qual o custo de armazenamento? | +644 KiB na base inicial |
| RQ5 | O plano SQL muda? | SCAN sem índice, SEARCH USING INDEX com índice para busca pontual |

**Alcance dos resultados:** laboratório em um único ambiente Linux x86_64 usando SQLite 3.46.1/Python 3.13.5. Os dados são sintéticos. Não há garantia para produção, aplicações diferentes ou versões futuras. A campanha original é independente da ampliação; **não combine tempos absolutos entre campanhas** como se fossem uma medição simultânea. O p unilateral exploratório na seletividade de 10% foi 0,0547: não houve evidência suficiente de benefício nesse nível sob o teste escolhido. Vários cenários foram avaliados sem correção de múltiplos testes.

## Estrutura

```text
lab05/
├── README.md
├── dashboard/
│   ├── app.py                 # Streamlit; análise exploratória
│   ├── core.py                # Cálculos e gráficos Plotly testáveis
│   └── requirements.txt
├── codigo/
│   ├── experimento_sqlite.py  # Campanha original
│   ├── analisar_resultados.py
│   ├── benchmark_extensao.py  # Nova coleta, intervalos e INSERT
│   ├── analise_extensao.py    # Estatística da nova coleta
│   └── gerar_graficos.py      # Figuras para o relatório
├── dados/
│   ├── medicoes_blocos.csv
│   ├── medicoes_intervalos.csv
│   ├── medicoes_insercoes.csv
│   ├── resumo_sessoes.csv
│   ├── resumo_sessoes_extensao.csv
│   ├── analise.json
│   ├── analise_extensao.json
│   ├── metadados.json
│   └── metadados_extensao.json
├── graficos/                  # PNG + SVG vetorial por RQ
├── documentos/                # DOCX/PDF no template docente
└── tests/                     # Testes de integridade e cálculos
```

## Validação automatizada e apresentação

**CI confirmado (28/11/2026):** os testes de dados e o smoke test do Streamlit passaram no [GitHub Actions](https://github.com/fesoaress/Laboratorio-Medicao-e-experimentacao/actions/runs/46199987184). O dashboard está disponível em [Streamlit Community Cloud](https://indexsql-puc.streamlit.app/).

- [Apresentação atualizada de 10 minutos](apresentacao/Roteiro_Dashboard_10min.md): Islayder 3 min, Vinícius 3min30 e Fernanda 3min30; inclui os **cinco** RQs, a extensão de intervalos e as inserções.
- [Guia para conferir e comprovar o GitHub Projects v2](documentos/Guia_GitHub_Projects.md); o [Projects #5 do grupo](https://github.com/users/fesoaress/projects/5) aparece no relatório do Lab03, mas sua configuração atual para o Lab05 ainda não foi validada.
- Verificação local: `pytest -q lab05/tests` e `python -m compileall -q lab05`.
- A validação de interface com `streamlit.testing.v1.AppTest` está programada para CI; a execução completa depende de instalar a biblioteca Streamlit.

## Execução local

Python 3.11+ com SQLite embutido, mais dependências de análise do `dashboard/requirements.txt` para o dashboard. Para executar o painel com os dados versionados:

```bash
pip install -r dashboard/requirements.txt
streamlit run dashboard/app.py
```

Para gerar figuras, análises e testes locais use também `pip install -r codigo/requirements_analise.txt`.

Para reproduzir a coleta **em uma pasta de saída separada** e evitar sobrescrever o snapshot do estudo:

```bash
python codigo/benchmark_extensao.py --outdir nova_coleta/dados
# A análise espera que os arquivos estejam em <root>/dados/.
python codigo/analise_extensao.py --root nova_coleta
# As figuras exigem também os arquivos da campanha original no root de análise.
```

Os resultados variam conforme a máquina e estado do sistema. Não execute benchmarks dentro de callbacks Streamlit. Para hospedar no Streamlit Community Cloud: selecione o repositório, a branch `Laboratorio-5` e o arquivo de entrada `lab05/dashboard/app.py`; são necessários os CSVs/JSONs presentes em `lab05/dados`. O dashboard publicado pode ser acessado em [indexsql-puc.streamlit.app](https://indexsql-puc.streamlit.app/).

## Relatório no modelo do professor

O documento preserva **Introdução → Contexto → Metodologia (3.1–3.6) → Resultados (4.1–4.3) → Conclusão → Referências**, com GQM, sete categorias, tabela de métricas, inovações, gráficos e ameaças à validade. O dashboard é **complementar**, não substitui o relatório.

O utilitário de montagem de Word (`codigo/atualizar_relatorio.py`) usa como base um DOCX anterior que está no pacote de entrega; o documento final já está fornecido em `documentos/`. O trabalho técnico está preparado; as 12 issues já possuem responsáveis GitHub identificados. Ainda faltam o link/screenshot real do GitHub Projects, a aplicação documentada do WIP, a validação da execução pelo trio, os nomes completos e a confirmação com o professor sobre a exclusividade do SQLite. Os resultados foram medidos no ambiente computacional de apoio, **não nos computadores dos integrantes**.