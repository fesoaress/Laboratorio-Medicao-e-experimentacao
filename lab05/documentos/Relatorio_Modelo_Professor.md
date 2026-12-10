<!-- Transcrição Markdown do relatório no modelo do professor. DOCX é a entrega principal. -->

# Relatório de Laboratório — LAB05

| Curso | Engenharia de Software |
| --- | --- |
| Disciplina | Laboratório de Experimentação de Software |
| Turno / Período | Noite / 6º |
| Professor(a) | Danilo Maia |
| Laboratório | Lab05 — Experimento em Software Real (SQLite) |
| Grupo (trio) | Islayder · Vinícius · Fernanda (completar nomes completos antes da entrega) |
| Repositório / GitHub Projects | https://github.com/fesoaress/Laboratorio-Medicao-e-experimentacao/tree/Laboratorio-5/lab05; Projects histórico do grupo: https://github.com/users/fesoaress/projects/5 (associação ao Lab05 e captura ainda não verificadas) |
| Data de entrega | Data de entrega a confirmar · revisão da coleta: 28/11/2026 |

## 1. Introdução

O SQLite é um mecanismo SQL embarcado utilizado em aplicações reais. Índices secundários podem acelerar consultas seletivas, mas também aumentam o custo de armazenamento e manutenção durante gravações. O problema investigado é, portanto, decidir em que perfis de acesso a indexação traz ganho líquido e em quais pode ser contraproducente. Estudamos o SQLite em execução local, e não repositórios do GitHub.

RQ1 — Busca pontual: em uma tabela de 60.000 registros, qual o impacto de um índice secundário sobre a latência de uma busca que retorna uma linha?

RQ2 — Seletividade: como a diferença de latência muda quando a consulta recupera 0,1%, 1%, 10%, 50% ou 100% dos registros?

RQ3 — Inserções: qual o custo de manter o índice durante operações de escrita em lotes de 150 registros?

RQ4 — Armazenamento: quanto o índice ocupa em páginas e bytes? RQ5 — Plano SQL: o otimizador passa de SCAN para SEARCH USING INDEX?

Hipóteses preliminares: índice mais eficiente para busca pontual e pequenos intervalos; ganho progressivamente menor em intervalos amplos; custo adicional de escrita e armazenamento; mudança de plano SQL. As perguntas complementares RQ2 e RQ3, a exploração interativa e o simulador constituem contribuições adicionais explicitadas na seção 3.6.

## 2. Contexto

O software real é o SQLite: um motor SQL embarcado, mantido e amplamente distribuído, conforme documentação oficial [1–3]. A coleta usou o SQLite 3.46.1 ligado ao Python 3.13.5 em ambiente Linux com 60 mil registros sintéticos por tabela. O objetivo não é medir produção ou prever desempenho em clientes de larga escala. A versão medida é a efetivamente disponível nesse ambiente, não necessariamente a versão oficial mais recente.

O Lab05 é um estudo experimental sobre um software real funcionando. Mantivemos a campanha original de buscas pontuais (21/11/2026), acrescentando uma campanha independente de intervalos e inserções (28/11/2026). Os tempos absolutos das duas campanhas não são comparados como se fossem a mesma execução; o contraste causal ocorre dentro de cada par com e sem índice em uma mesma campanha.

O estudo reaproveita a instrumentação e os dados versionados dos laboratórios anteriores, aplica testes de hipótese explorados no Lab04 e aprofunda a decisão de desempenho ao discutir o trade-off entre leitura, escrita e armazenamento. O GitHub concentra o código, os dados brutos e as issues organizadas por sprint; a interface Streamlit carrega dados estáticos para exploração.

## 3. Metodologia

### 3.1 Principais Desafios

O desafio central foi obter medições comparáveis em presença de cache, agendamento de CPU, custo de instrumentação Python e tempos reduzidos a microssegundos. Para não tratar chamadas individuais como réplicas independentes, usamos blocos e agregamos por sessão. As duas campanhas ocorreram no mesmo tipo de ambiente Linux, mas em datas distintas, portanto não permitem comparações diretas de latência absoluta entre os tipos de consulta.

A nova campanha adicionou duas dificuldades: consultas que retornam muitos registros geram custo de acesso à tabela mesmo quando o índice é utilizado; a escrita também precisa atualizar a árvore de índice. Controlamos dados, SQL lógico, chaves e ordem alternada, e recriamos uma cópia idêntica do banco a cada sessão de inserções. Permanecem riscos de cache, hardware compartilhado, sequencialidade das sessões e ausência de testes em produção.

### 3.2 Tomadas de Decisão

Goal (GQM): analisar a indexação secundária no SQLite para avaliar o efeito sobre a latência de consultas e inserções, o plano do otimizador e o armazenamento, do ponto de vista do desenvolvedor, em um experimento controlado local com dados sintéticos. Perguntas e métricas estão vinculadas na tabela abaixo.

| Pergunta GQM | Métricas | Interpretação |
| --- | --- | --- |
| RQ1 · Busca pontual | ms por consulta; mediana; aceleração; teste dos sinais | Efeito para busca de uma chave específica |
| RQ2 · Intervalos | tempo em cinco seletividades; razão sem/com; IC local | Quando o índice ajuda, empata ou prejudica |
| RQ3 · Inserção | ms por lote de 150 linhas; % de sobrecusto | Custo de manutenção durante transações |
| RQ4 · Armazenamento | páginas × 4096; variação KiB | Espaço adicional do índice |
| RQ5 · Plano | EXPLAIN QUERY PLAN por cenário | SCAN ou SEARCH USING INDEX |

Entidades e atributos: motor SQLite e tabelas sintéticas; atributos externos = latência por operação e por lote; atributos internos = índice secundário e plano SQL; recursos = páginas do arquivo. Variáveis independentes: presença do índice e seletividade (largura do intervalo). Variáveis dependentes: tempo em milissegundos, ganho relativo e custo de inserção; dados, máquinas e consultas são controlados dentro de cada campanha.

Escalas: duração, contagem, razão e bytes são medidas quantitativas de razão; rótulos SCAN/SEARCH e com/sem índice são nominais. A mediana dos blocos resume a distribuição; o nível inferencial é a sessão. A aceleração sem/com acima de 1 significa benefício do índice; abaixo de 1, prejuízo. Diferenças negativas não devem ser chamadas de ganho.

As sete categorias do professor foram mantidas. A etapa transversal inclui duas campanhas locais independentes com medidas repetidas; a inferência continua restrita ao ambiente sintético.

| Categoria | Classificação | Justificativa |
| --- | --- | --- |
| 1. Natureza | Aplicada | Investiga uma decisão concreta de projeto de banco de dados. |
| 2. Objetivos | Explicativa | Manipula a indexação e observa seu efeito no tempo, com mecanismo SQL verificável. |
| 3. Abordagem | Quantitativa | Coleta tempos e espaço ocupados, expressos numericamente. |
| 4. Procedimentos | Experimental, em laboratório | Define dois tratamentos e executa o software real. |
| 5. Tempo | Transversal com medidas repetidas | Duas campanhas em datas distintas, com blocos e sessões repetidos dentro de cada campanha. |
| 6. Controle | Controlado, pareado | Mantém dados, consulta lógica, máquina e chaves iguais; alterna ordem. |
| 7. Nível de evidência | Evidência experimental local; generalização restrita | Evidência em um host Linux com dados sintéticos; não garante desempenho em aplicações reais. |

Tratamentos A e B: duas tabelas idênticas de 60.000 linhas, respectivamente sem índice secundário e com CREATE INDEX idx_chave_pedidos_com ON pedidos_com(chave). Em busca pontual ambas utilizam chave = ?. Na extensão, com as mesmas condições em cada par, variamos a largura entre 0,1% e 100% da tabela usando SUM(LENGTH(valor)) e a cláusula BETWEEN. Essa agregação evita confundir o custo de transmitir milhares de linhas ao Python com o custo interno do SQL.

As consultas por intervalo buscaram a mesma faixa de chaves em ambos os tratamentos, validando o mesmo resultado numérico. A campanha usou 10 sessões × 6 blocos × 5 seletividades × 2 tratamentos = 600 linhas de medição; as quantidades de consultas por bloco variaram com a seletividade para controlar o tempo total (35, 24, 12, 5 e 3 chamadas, respectivamente). A ordem dos tratamentos foi alternada.

Para inserções, cada sessão partiu de uma cópia nova do banco original. Em cada um de oito blocos por sessão, os mesmos 150 registros foram inseridos nas duas tabelas, em transações BEGIN IMMEDIATE ... COMMIT medidas integralmente; a ordem também foi alternada. Foram 160 medições de lote (80 pares), correspondentes a 12.000 INSERTs por tratamento. A comparação inclui o custo de confirmação da transação.

Análise estatística: as medianas dos blocos descrevem cada tratamento. Para inferência exploratória, resume-se cada sessão pela mediana de seus blocos, e aplica-se teste exato unilateral dos sinais (α=0,05) ao sinal da diferença; o bootstrap de 20 mil reamostragens é feito por sessão para a razão de medianas, não por INSERT/SELECT. Várias seletividades foram examinadas sem correção de multiplicidade; os p-valores das faixas são exploratórios, e sessões sequenciais podem não ser independentes.

Metodologia de análise: a busca pontual usa 10 sessões, 80 pares e 8.000 consultas no total em 21/11. A extensão de 28/11 usa 600 linhas de intervalo e 160 linhas de inserção; o tamanho do índice foi calculado por PRAGMA page_count × page_size. Todos os arquivos identificam os dados como sintéticos. O código do dashboard apenas consulta CSVs/JSONs versionados, sem executar benchmarks na nuvem.

### 3.3 Etapas

| Etapa | Entrega efetiva e evidência | Responsável(is) — divisão planejada |
| --- | --- | --- |
| Lab05S01 (5 pts) · #100–#102 | Proposta, fontes para os três critérios, RQs, GQM, categorias e piloto de 20 pares; arquivos preparados. | Divisão proposta: Islayder — método; Vinícius — instrumentação; Fernanda — análise. |
| Lab05S02 (5 pts) · #103–#105 | Campanha pontual, validações e estatística por sessão; extensão local com consultas por intervalo e inserção; CSVs e metadados. | Divisão proposta: Islayder — validade; Vinícius — coleta; Fernanda — estatística. |
| Lab05S03 (5 pts) · #106–#108 | Discussão do trade-off de leitura/escrita e ameaças à validade; dashboard Streamlit e visualizações revisadas. | Divisão proposta: Islayder — documento; Vinícius — SQL; Fernanda — impacto. |
| Entrega final (5 pts) · #109–#111 | Relatório no template do professor, gráficos por RQ, dashboard e código no GitHub, slides/roteiro em revisão. | Divisão proposta: Islayder 3min; Vinícius 3min30; Fernanda 3min30. |

O código e as medições foram produzidos neste ambiente de apoio computacional, não diretamente nas máquinas do trio. As issues #100–#111 registram a divisão planejada entre os participantes: Islayder (GitHub `Islayder`: #100, #103, #106, #109), Vinícius (GitHub `viniciusgomesrod`: #101, #104, #107, #110) e Fernanda (GitHub `fesoaress`: #102, #105, #108, #111). Todas precisam de revisão individual antes de serem marcadas como concluídas; os assignees, por si, não comprovam autoria da execução.

Planejamento por sprint: S01 #100–#102, S02 #103–#105, S03 #106–#108 e entrega final #109–#111. O README e o relatório do GitHub devem apontar para a branch Laboratorio-5 e o PR #99; os artefatos novos ampliam, mas não apagam as campanhas anteriores.

#### Configuração do processo — GitHub Projects v2

Fluxo requerido pelo modelo: Backlog → To Do → Doing → Review → Done. Este fluxo está descrito como requisito e proposta; não há confirmação de que o Projects v2 tenha sido configurado com essas colunas.

Política WIP proposta para adoção: no máximo 2 issues em Doing simultaneamente, e no máximo 2 em Review; ao atingir o limite, concluir/revisar trabalho em andamento antes de começar outra tarefa. O limite ainda precisa ser aplicado e validado no quadro real.

Captura obrigatória do board: PENDENTE. Incluir imagem autêntica do GitHub Projects v2, com seu link, colunas, status e limites de WIP observáveis. Não há print verificado para inserir neste documento.

As issues demonstram planejamento no GitHub, não movimentações de Kanban nem aprovação das sprints. Ao concluir as etapas, anexar commits e evidências, registrar as evidências de cada participante e somente então atualizar os status do quadro.

### 3.4 Ferramentas

- Python 3.13.5, sqlite3 / SQLite 3.46.1; benchmarks locais reproduzíveis nas duas campanhas.

- GitHub (issues #100–#111; branch Laboratorio-5; PR #99); o GitHub Projects v2 e o print real do Kanban permanecem pendentes de comprovação.

- Linux x86_64, 5 CPUs lógicas; seeds 20261121 (campanha pontual) e 20261128 (extensão).

- time.perf_counter_ns() para blocos de SELECT e transações de INSERT, excluindo preparação de parâmetros.

- SQLite: automatic_index=OFF, cache_size=-2048, temp_store=MEMORY; na extensão synchronous=FULL. Mesmas consultas lógicas por tratamento e ordem alternada.

- pandas, NumPy e SciPy para validação, estatística e teste dos sinais; Matplotlib para figuras do relatório; Plotly e Streamlit para exploração interativa sem benchmarking em hospedagem.

- Arquivos: codigo/experimento_sqlite.py e analisar_resultados.py (original), benchmark_extensao.py, analise_extensao.py, gerar_graficos.py; dashboard/app.py e core.py; dados/*.csv e *.json.

Reprodução: instalar dependências em ambiente Python e executar benchmark_extensao.py em pasta temporária, depois analise_extensao.py e gerar_graficos.py. Não reexecutar sobre os CSVs originais sem salvar snapshot: benchmarks podem gerar números diferentes dependendo do host. Para a interface, usar streamlit run dashboard/app.py.

### 3.5 Tabela de Métricas

| RQ | Métrica | Regra de cálculo / definição operacional | Unidade | Evidência |
| --- | --- | --- | --- | --- |
| RQ1 | Latência por consulta | tempo_total_ms / 50 (mediana dos blocos) | ms/consulta | medicoes_blocos.csv |
| RQ1 | Aceleração pontual | mediana_sem / mediana_com | × | analise.json |
| RQ1 | Teste dos sinais | 10 sinais de diferenças das medianas de sessão | p | resumo_sessoes.csv |
| RQ2 | Latência por intervalo | tempo_total_ms / nº SELECT; 5 níveis de seletividade | ms/consulta | medicoes_intervalos.csv |
| RQ2 | Aceleração e IC | razão das medianas; bootstrap por sessão (20 mil) | × | analise_extensao.json |
| RQ3 | Tempo por lote | BEGIN + 150 INSERTs + COMMIT | ms/lote | medicoes_insercoes.csv |
| RQ3 | Sobrecusto relativo | 100 × (mediana_com / mediana_sem − 1) | % | analise_extensao.json |
| RQ4 | Espaço extra | (pages_after − pages_before) × page_size | bytes | metadados.json |
| RQ5 | Plano | SQL EXPLAIN QUERY PLAN; tipo SCAN/SEARCH | nominal | metadados_extensao.json |

### 3.6 Inovações Propostas pelo Grupo (30% da nota)

Inovação 1: introduzimos a RQ2, medindo diferentes seletividades de 0,1% a 100%, para localizar o ponto em que o índice deixa de compensar. Inovação 2: incluímos a RQ3 sobre escrita transacional e custos de manutenção do índice, não contemplada pela simples busca pontual. Inovação 3: implementamos o dashboard Streamlit, com filtros por perfil de consulta, gráficos pareados e simulador de custo-benefício baseado nos CSVs e sem execução de SQL na hospedagem.

Inovação metodológica: mantivemos chaves idênticas, alternância de ordem, validação de resultado SQL e inferência no nível da sessão. O painel permite investigar as evidências e não apenas observar uma média; o simulador calcula leituras × (sem − com) menos inserções × (tempo do lote com − sem)/150. É uma extrapolação linear e exclui o custo de construção do índice, concorrência e alterações de infraestrutura. Os resultados dessas inovações estão discutidos na seção 4.

## 4. Resultados

### 4.1 Coleta de Dados

Campanha A (21/11/2026): duas tabelas de 60 mil linhas; 10 sessões; 80 pares de blocos; 160 linhas CSV; 4 mil consultas pontuais por tratamento. Campanha B (28/11/2026): 600 medições de consultas por intervalo (300 pares) e 160 medições de transações de inserção (80 pares); 12 mil INSERTs por tratamento. Não há dados pessoais, perdas de registros ou pares incompletos nos arquivos conferidos.

O piloto preliminar continua separado da campanha A. Na campanha B, as consultas foram agregações SUM(LENGTH(valor)) para faixas de 60 a 60 mil registros; na escrita, as duas tabelas receberam as mesmas linhas e a igualdade de resultados/quantidades foi validada. Cada campanha registra versão, semente, SQL, quantidade e parâmetros em JSON; os dados não representam carga real de usuários.

### 4.2 Visualização Gráfica

RQ1 — Quanto a busca pontual acelera com o índice? As dez sessões foram comparadas em pares, exibindo ambos os tempos em eixo logarítmico.

![Figura 1](../graficos/01_busca_pontual_pareada.svg)

Figura 1. Busca pontual: tempos por sessão em escala log, sem ocultar o cenário de menor latência.

![Figura 2](../graficos/02_intervalos_aceleracao.svg)

Figura 2. RQ2: aceleração por seletividade; 1× é o ponto de equivalência descritiva.

![Figura 3](../graficos/03_intervalos_latencia.svg)

Figura 3. RQ2: latência mediana em milissegundos para cinco faixas de consulta.

RQ3 — Qual o custo adicional da indexação nas inserções?

![Figura 4](../graficos/04_insercoes_pareadas.svg)

Figura 4. Custo de lotes com 150 inserções + COMMIT, apresentado por sessão.

RQ4 — Qual espaço o índice acrescenta? A variação mensurada foi de 644 KiB.

![Figura 5](../graficos/05_armazenamento.svg)

Figura 5. Espaço original e espaço extra do índice, em KiB.

RQ5 — O plano do SQLite mudou com o índice?

![Figura 6](../graficos/06_plano_execucao.svg)

Figura 6. Mecanismo SQL: varredura SCAN versus pesquisa SEARCH USING INDEX.

### 4.3 Discussão

| Indicador descritivo | Sem índice | Com índice |
| --- | --- | --- |
| Mediana das médias por bloco | 2,10297 ms | 0,006355 ms |
| Média das médias por bloco | 2,12491 ms | 0,006403 ms |
| Número de consultas | 4.000 | 4.000 |

RQ1: a mediana das médias por bloco foi de 2,10297 ms sem índice e 0,006355 ms com índice: razão de 330,9× e redução descritiva de 99,70% para busca pontual. A diferença não é um ganho de throughput nem uma promessa de aplicativo real. Os valores são de 21/11/2026 e não foram combinados com a coleta ampliada.

As dez sessões da busca pontual favoreceram o índice; o teste dos sinais unilateral deu p=0,00097656 (α=0,05), rejeitando H₀ para essa comparação local. O IC bootstrap de 95% para razão das medianas por sessão foi aproximadamente 320,4× a 355,4×. Sessões sequenciais no mesmo host não oferecem amostragem de máquinas distintas; a evidência é local.

RQ2: nos intervalos de 0,1% e 1%, o índice apresentou acelerações medianas descritivas de 52,7× e 8,4×. Em 10%, a diferença foi pequena, cerca de 2% (8 das 10 sessões favorecendo o índice; p unilateral exploratório=0,0547, acima de α=0,05). Esse resultado não sustenta evidência inferencial suficiente para superioridade no teste escolhido.

Em 50% e 100%, as medianas por bloco foram, respectivamente, 3,551 vs 12,575 ms e 4,453 vs 25,044 ms (sem vs com). Nessa consulta agregada, usar o índice foi cerca de 3,5× e 5,6× mais lento. A seletividade afeta a vantagem; resultados opostos não podem ser descartados porque contrariam uma expectativa inicial. As cinco comparações são exploratórias e não ajustadas para múltiplos testes.

RQ3: na inserção de lotes com 150 registros e COMMIT, a mediana de 80 blocos foi 1,167 ms sem índice e 1,312 ms com índice, sobrecusto de 12,4%. Nas dez sessões, a mediana com índice foi maior (p unilateral dos sinais=0,00097656); também aqui, são dados locais, e o resultado depende do tipo de transação e do meio de armazenamento.

RQ4: a criação do índice na base inicial acrescentou 161 páginas de 4.096 bytes: 659.456 bytes = 644 KiB. Esse é o espaço medido apenas para a estrutura secundária, não um custo universal por registro. A tela de armazenamento usa uma barra empilhada para destacar a parcela adicional sem esconder o restante do arquivo.

RQ5: o EXPLAIN QUERY PLAN mostrou SCAN pedidos_sem sem índice e SEARCH pedidos_com USING INDEX idx_chave_pedidos_com (chave=?) para a busca seletiva. A consulta por intervalos usa BETWEEN; o índice pode continuar selecionado pelo plano mesmo quando se torna mais lento por exigir muitos acessos à tabela. A interpretação deve considerar seletividade e custo por consulta.

O simulador do Streamlit é um apoio didático: quantidade hipotética de consultas × diferença de latência da faixa selecionada menos quantidade de inserções × diferença média por registro derivada do lote de 150. Ele não mede cenários de produção e não inclui o custo inicial de CREATE INDEX, mudanças de cache, concorrência, hardware ou tamanho de tabelas ao longo do tempo; assim, não deve ser utilizado como recomendação automática de negócio.

Do ponto de vista de uma consultoria de engenharia de software, o resultado recomenda identificar consultas críticas e frequência real de leituras versus escritas, medir seletividades com dados representativos, conferir EXPLAIN QUERY PLAN, e testar alternativas sob carga controlada antes de adotar índices. Uma melhoria pode exigir cobrir a consulta por índice ou reescrever o SQL em vez de simplesmente adicionar uma B-tree.

Ameaças: validade de conclusão (10 sessões e medidas sequenciais); interna (cache e variação da CPU); construto (busca pontual e agregação SQL não são todos os usos do SQLite; tempo por lote inclui COMMIT); externa (um host Linux e dados sintéticos). Outras ressalvas: comparações múltiplas exploratórias e ausência do custo de criação de índice. A tabela abaixo detalha mitigadores e limites.

| Tipo de validade | Ameaça específica | Mitigação / limitação |
| --- | --- | --- |
| Conclusão | Pseudorreplicação, autocorrelação de sessões e ruído do temporizador. | Mediana por sessão e teste dos sinais; dependência possível de sessões sequenciais e testes múltiplos não corrigidos. |
| Interna | Cache, carga da CPU, ordem e otimizações do motor. | Ordem alternada e mesmas condições; cache, CPU compartilhada e expansão de tabela ao longo de lotes podem afetar tempos. |
| Construto | Busca pontual seletiva e overhead do Python não representam qualquer workload. | Consulta pontual, intervalos agregados e lotes de 150 INSERTs não representam todas as operações SQL e incluem Python/COMMIT. |
| Externa | Uma máquina Linux, SQLite 3.46.1 e 60 mil dados sintéticos. | Linux com dados sintéticos, sem concorrência nem serviço real; validação em carga real permanece necessária. |

Ética e segurança: o benchmark não solicita dados reais nem sobrecarrega serviços de terceiros. Os CSVs sintetizados e scripts estão no repositório; o dashboard não executa benchmarks na hospedagem. Isso impede que leitores confundam uma medição de nuvem Streamlit com o ambiente de avaliação de desempenho.

## 5. Conclusão

RQ1: houve ganho expressivo para a busca pontual, com mediana de 330,9× na razão de medianas de blocos. RQ2: consultas com baixa seletividade foram beneficiadas, mas o cenário com índice tornou-se mais lento quando o intervalo cobriu 50–100% da tabela. Isso evidencia que a vantagem da indexação depende do padrão de acesso, não apenas da existência de um índice.

RQ3: a manutenção do índice acrescentou aproximadamente 12,4% ao tempo mediano de lotes de inserção na campanha ampliada. RQ4: a estrutura ocupou 644 KiB adicionais para a base inicial de 60 mil registros. RQ5: o plano SQL confirmou a distinção SCAN/SEARCH USING INDEX. As análises exploratórias foram acompanhadas de avaliações pareadas, inferência por sessão e limites de generalização.

O dashboard Streamlit complementa, mas não substitui, este relatório obrigatório. Ele oferece comparações por faixa de seletividade, visualização dos pares de sessão, arquivos para auditoria e simulações de cenários hipotéticos de leitura e escrita. O trabalho conserva a seção de inovação prevista no template do professor, sem alterar o formato da entrega.

Recomendações acionáveis: medir o perfil de consultas da aplicação; verificar seletividade e planos SQL; fazer benchmark com dados representativos; contabilizar os custos em inserções e armazenamento; testar em hardware e volume próximos aos reais antes do deploy. Trabalhos futuros: medir criação de índices, consultas com múltiplas colunas, UPDATE/DELETE, concorrência, WAL e diferentes versões do motor.

Pendências de entrega não inferidas: aprovação do trio; confirmar exclusividade do SQLite; preencher nomes completos e prazo; criar ou comprovar o GitHub Projects com WIP aplicado, estados reais e screenshot; validar contribuições e conclusão de cada issue no quadro e revisar o PR. As medições desta versão vieram do ambiente de apoio computacional e não devem ser atribuídas sem evidência pessoal aos estudantes.

## 6. Referências

[1] SQLite. *About SQLite*. https://www.sqlite.org/about.html (consulta: 28 nov. 2026).

[2] SQLite. *Release History / 3.54.1 de 16 outubro 2026*. https://www.sqlite.org/changes.html (consulta: 28 nov. 2026).

[3] SQLite. *Most Widely Deployed SQL Database Engine*. https://www.sqlite.org/mostdeployed.html (consulta: 28 nov. 2026). Observação: a estimativa de bancos ativos é do próprio projeto.

[4] SQLite. *EXPLAIN QUERY PLAN*. https://www.sqlite.org/eqp.html (consulta: 28 nov. 2026).

[5] PUC Minas, Prof. Danilo Maia. *Laboratório 05 — Experimento em Software Real*. Enunciado fornecido na disciplina, 2026.

[6] Grupo Lab05. Dados: medicoes_blocos.csv (21/11), medicoes_intervalos.csv e medicoes_insercoes.csv (28/11), JSONs de análise e scripts reprodutíveis, biblioteca SQLite 3.46.1; dados sintéticos locais.

[7] Vídeo indicado no template de relatório da disciplina. https://www.youtube.com/shorts/YwnaeO95AN8 (referência incluída conforme orientação do modelo; não utilizada para fundamentar resultados).
