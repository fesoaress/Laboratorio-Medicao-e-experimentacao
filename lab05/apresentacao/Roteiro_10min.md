# Lab05 — apresentação final em 10 minutos (cinco RQs)

**Formato principal:** demonstrar o dashboard Streamlit, com os slides revisados como plano B. **Escopo:** todas as medições são locais com dados sintéticos; não são dados de produção.

## Islayder — 3 minutos · slides 1–3

1. **Cenário e pergunta** — quando o índice no SQLite compensa, considerando leitura, escrita e espaço? Explicar por que SQLite atende real/em operação/alto impacto.
2. **Objeto e método** — versão efetivamente medida SQLite 3.46.1; Python 3.13.5; Linux; duas tabelas com 60 mil linhas sintéticas.
3. **Cinco RQs e GQM** — RQ1 busca pontual, RQ2 seletividade, RQ3 inserções, RQ4 armazenamento, RQ5 plano. Enunciar que avaliamos o custo-benefício, não apenas um benchmark de leitura.

## Vinícius — 3min30 · slides 4–7

4. **Desenho experimental** — com/sem índice, SQL lógico equivalente; campanha original de 21/11 e extensão de 28/11 independentes, comparações pareadas e alternância.
5. **RQ1** — busca pontual ~330,9 vezes mais rápida com índice; teste unilateral dos sinais por sessão p≈0,000977 (10/10 sessões).
6. **RQ2: seletividade** — 0,1% ~52,7×, 1% ~8,4×, 10% praticamente empate, 50% ~3,5× mais lento, 100% ~5,6× mais lento. O 1× no gráfico é o equilíbrio.
7. **RQ2: tempos** — em 10% o p unilateral exploratório ≈0,0547: sem evidência suficiente de ganho sob o teste escolhido. Os vários testes por seletividade não foram corrigidos por multiplicidade.

## Fernanda — 3min30 · slides 8–10

8. **RQ3 + RQ4** — inserir lotes de 150 itens (incluindo COMMIT) ficou 12,4% mais lento com índice; criar o índice usou 644 KiB a mais na base original.
9. **Inferência e limites** — sessão como unidade inferencial; dados sintéticos de um único host; cache/CPU/tempos curtos, sessões sequenciais; extrapolação do simulador é hipotética, não produção.
10. **Conclusão prática** — escolha índice pela seletividade, perfil de escrita e espaço; medir o workload e verificar `EXPLAIN QUERY PLAN` em vez de generalizar.

## Perguntas de banca prováveis

- **O índice sempre ajuda?** Não: beneficia consultas seletivas e pode piorar intervalos grandes e escrita.
- **O que é o p-valor de 0,0547?** Sob o teste unilateral de sinais e a referência nula, não atingiu 5% para aquele cenário exploratório; não comprova equivalência.
- **Por que comparar sessões em vez de cada execução como independente?** Para reduzir pseudorreplicação.
- **Foi feito em produção?** Não; SQLite real rodando localmente com 60 mil registros sintéticos por tabela.
- **O simulador prevê economia?** Não; mostra apenas uma projeção linear sob premissas simplificadas.

**Relatório:** respeita o template do professor (Introdução, Contexto, Metodologia 3.1–3.6, Resultados 4.1–4.3, Conclusão e Referências). **Validação:** [workflow CI](https://github.com/fesoaress/Laboratorio-Medicao-e-experimentacao/actions/workflows/lab05-validacao.yml), testado em 28/11/2026. **Pendência:** GitHub Projects v2 com link/print real e revisão do trio.
