# Lab05 — SQLite Index Lab

**PUC Minas — Laboratório de Experimentação de Software.** Estudo do SQLite real em execução local, com dados sintéticos; comparação com/sem índice secundário.

A entrega reúne o **relatório no modelo do professor** (não um artigo científico), um **dashboard Streamlit** para explorar os dados, scripts reproduzíveis e registros brutos. A ampliação complementa a busca pontual original com seletividade de intervalos, inserções e armazenamento.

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

Os resultados variam conforme a máquina e estado do sistema. Não execute benchmarks dentro de callbacks Streamlit. Para hospedar no Streamlit Community Cloud: selecione o repositório, a branch `Laboratorio-5` e o arquivo de entrada `lab05/dashboard/app.py`; são necessários os CSVs/JSONs presentes em `lab05/dados`. A publicação é um passo externo à construção do código e não foi realizada automaticamente.

## Relatório no modelo do professor

O documento preserva **Introdução → Contexto → Metodologia (3.1–3.6) → Resultados (4.1–4.3) → Conclusão → Referências**, com GQM, sete categorias, tabela de métricas, inovações, gráficos e ameaças à validade. O dashboard é **complementar**, não substitui o relatório.

O utilitário de montagem de Word (`codigo/atualizar_relatorio.py`) usa como base um DOCX anterior que está no pacote de entrega; o documento final já está fornecido em `documentos/`. O trabalho técnico está preparado; antes da entrega acadêmica é necessário preencher nomes completos, link/screenshot real do GitHub Projects, WIP, comprovar a movimentação/assignees das issues do trio, confirmar que nenhum outro grupo escolheu SQLite e revisar os resultados. Os resultados foram medidos no ambiente computacional de apoio, **não nos computadores dos integrantes**.