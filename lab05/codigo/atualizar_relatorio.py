#!/usr/bin/env python3
"""Atualiza o relatório DOCX no formato original do professor; não vira artigo."""
from __future__ import annotations
import json
from pathlib import Path
from docx import Document
from docx.shared import Inches,Pt,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'documentos'/'Relatorio_Base_Anterior.docx'
OUTPUT=ROOT/'documentos'/'Relatorio_Lab05_Ampliado_Modelo_Professor.docx'
R=json.loads((ROOT/'dados'/'analise_extensao.json').read_text(encoding='utf-8'))
rows=R['intervalos'];W=R['insercoes']
d=Document(SOURCE)
P=list(d.paragraphs)

def put(i,s):
    # preserva a ordem, estilo e propriedades do parágrafo original
    p=P[i];p.clear();r=p.add_run(s);r.font.size=Pt(10);r.font.color.rgb=RGBColor(37,55,77)
    return p

def replacepic(i,path):
    p=P[i];p.clear();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.add_run().add_picture(str(ROOT/'graficos'/path),width=Inches(6.25))

def tablefill(t,lines):
    while len(t.rows)<len(lines):t.add_row()
    for i,row in enumerate(lines):
        for j,txt in enumerate(row):
            c=t.cell(i,j);c.text=str(txt)
            for p in c.paragraphs:
                for run in p.runs:run.font.size=Pt(8)

def format_pct(v): return str(v).replace('.',',')

# Identificação: manter a mesma tabela do template, sem inventar nomes/Projects.
d.tables[0].cell(7,1).text='Data de entrega a confirmar · revisão da coleta: 28/11/2026'

put(3,'O SQLite é um mecanismo SQL embarcado utilizado em aplicações reais. Índices secundários podem acelerar consultas seletivas, mas também aumentam o custo de armazenamento e manutenção durante gravações. O problema investigado é, portanto, decidir em que perfis de acesso a indexação traz ganho líquido e em quais pode ser contraproducente. Estudamos o SQLite em execução local, e não repositórios do GitHub.')
put(4,'RQ1 — Busca pontual: em uma tabela de 60.000 registros, qual o impacto de um índice secundário sobre a latência de uma busca que retorna uma linha?')
put(5,'RQ2 — Seletividade: como a diferença de latência muda quando a consulta recupera 0,1%, 1%, 10%, 50% ou 100% dos registros?')
put(6,'RQ3 — Inserções: qual o custo de manter o índice durante operações de escrita em lotes de 150 registros?')
put(7,'RQ4 — Armazenamento: quanto o índice ocupa em páginas e bytes? RQ5 — Plano SQL: o otimizador passa de SCAN para SEARCH USING INDEX?')
put(8,'Hipóteses preliminares: índice mais eficiente para busca pontual e pequenos intervalos; ganho progressivamente menor em intervalos amplos; custo adicional de escrita e armazenamento; mudança de plano SQL. As perguntas complementares RQ2 e RQ3, a exploração interativa e o simulador constituem contribuições adicionais explicitadas na seção 3.6.')

put(10,'O software real é o SQLite: um motor SQL embarcado, mantido e amplamente distribuído, conforme documentação oficial [1–3]. A coleta usou o SQLite 3.46.1 ligado ao Python 3.13.5 em ambiente Linux com 60 mil registros sintéticos por tabela. O objetivo não é medir produção ou prever desempenho em clientes de larga escala. A versão medida é a efetivamente disponível nesse ambiente, não necessariamente a versão oficial mais recente.')
put(11,'O Lab05 é um estudo experimental sobre um software real funcionando. Mantivemos a campanha original de buscas pontuais (21/11/2026), acrescentando uma campanha independente de intervalos e inserções (28/11/2026). Os tempos absolutos das duas campanhas não são comparados como se fossem a mesma execução; o contraste causal ocorre dentro de cada par com e sem índice em uma mesma campanha.')
put(12,'O estudo reaproveita a instrumentação e os dados versionados dos laboratórios anteriores, aplica testes de hipótese explorados no Lab04 e aprofunda a decisão de desempenho ao discutir o trade-off entre leitura, escrita e armazenamento. O GitHub concentra o código, os dados brutos e as issues organizadas por sprint; a interface Streamlit carrega dados estáticos para exploração.')

put(15,'O desafio central foi obter medições comparáveis em presença de cache, agendamento de CPU, custo de instrumentação Python e tempos reduzidos a microssegundos. Para não tratar chamadas individuais como réplicas independentes, usamos blocos e agregamos por sessão. As duas campanhas ocorreram no mesmo tipo de ambiente Linux, mas em datas distintas, portanto não permitem comparações diretas de latência absoluta entre os tipos de consulta.')
put(16,'A nova campanha adicionou duas dificuldades: consultas que retornam muitos registros geram custo de acesso à tabela mesmo quando o índice é utilizado; a escrita também precisa atualizar a árvore de índice. Controlamos dados, SQL lógico, chaves e ordem alternada, e recriamos uma cópia idêntica do banco a cada sessão de inserções. Permanecem riscos de cache, hardware compartilhado, sequencialidade das sessões e ausência de testes em produção.')
put(18,'Goal (GQM): analisar a indexação secundária no SQLite para avaliar o efeito sobre a latência de consultas e inserções, o plano do otimizador e o armazenamento, do ponto de vista do desenvolvedor, em um experimento controlado local com dados sintéticos. Perguntas e métricas estão vinculadas na tabela abaixo.')

tablefill(d.tables[1],[
 ['Pergunta GQM','Métricas','Interpretação'],
 ['RQ1 · Busca pontual','ms por consulta; mediana; aceleração; teste dos sinais','Efeito para busca de uma chave específica'],
 ['RQ2 · Intervalos','tempo em cinco seletividades; razão sem/com; IC local','Quando o índice ajuda, empata ou prejudica'],
 ['RQ3 · Inserção','ms por lote de 150 linhas; % de sobrecusto','Custo de manutenção durante transações'],
 ['RQ4 · Armazenamento','páginas × 4096; variação KiB','Espaço adicional do índice'],
 ['RQ5 · Plano','EXPLAIN QUERY PLAN por cenário','SCAN ou SEARCH USING INDEX']
])
put(20,'Entidades e atributos: motor SQLite e tabelas sintéticas; atributos externos = latência por operação e por lote; atributos internos = índice secundário e plano SQL; recursos = páginas do arquivo. Variáveis independentes: presença do índice e seletividade (largura do intervalo). Variáveis dependentes: tempo em milissegundos, ganho relativo e custo de inserção; dados, máquinas e consultas são controlados dentro de cada campanha.')
put(21,'Escalas: duração, contagem, razão e bytes são medidas quantitativas de razão; rótulos SCAN/SEARCH e com/sem índice são nominais. A mediana dos blocos resume a distribuição; o nível inferencial é a sessão. A aceleração sem/com acima de 1 significa benefício do índice; abaixo de 1, prejuízo. Diferenças negativas não devem ser chamadas de ganho.')
put(22,'As sete categorias do professor foram mantidas. A etapa transversal inclui duas campanhas locais independentes com medidas repetidas; a inferência continua restrita ao ambiente sintético.')
put(24,'Tratamentos A e B: duas tabelas idênticas de 60.000 linhas, respectivamente sem índice secundário e com CREATE INDEX idx_chave_pedidos_com ON pedidos_com(chave). Em busca pontual ambas utilizam chave = ?. Na extensão, com as mesmas condições em cada par, variamos a largura entre 0,1% e 100% da tabela usando SUM(LENGTH(valor)) e a cláusula BETWEEN. Essa agregação evita confundir o custo de transmitir milhares de linhas ao Python com o custo interno do SQL.')
put(25,'As consultas por intervalo buscaram a mesma faixa de chaves em ambos os tratamentos, validando o mesmo resultado numérico. A campanha usou 10 sessões × 6 blocos × 5 seletividades × 2 tratamentos = 600 linhas de medição; as quantidades de consultas por bloco variaram com a seletividade para controlar o tempo total (35, 24, 12, 5 e 3 chamadas, respectivamente). A ordem dos tratamentos foi alternada.')
put(26,'Para inserções, cada sessão partiu de uma cópia nova do banco original. Em cada um de oito blocos por sessão, os mesmos 150 registros foram inseridos nas duas tabelas, em transações BEGIN IMMEDIATE ... COMMIT medidas integralmente; a ordem também foi alternada. Foram 160 medições de lote (80 pares), correspondentes a 12.000 INSERTs por tratamento. A comparação inclui o custo de confirmação da transação.')
put(27,'Análise estatística: as medianas dos blocos descrevem cada tratamento. Para inferência exploratória, resume-se cada sessão pela mediana de seus blocos, e aplica-se teste exato unilateral dos sinais (α=0,05) ao sinal da diferença; o bootstrap de 20 mil reamostragens é feito por sessão para a razão de medianas, não por INSERT/SELECT. Várias seletividades foram examinadas sem correção de multiplicidade; os p-valores das faixas são exploratórios, e sessões sequenciais podem não ser independentes.')
put(28,'Metodologia de análise: a busca pontual usa 10 sessões, 80 pares e 8.000 consultas no total em 21/11. A extensão de 28/11 usa 600 linhas de intervalo e 160 linhas de inserção; o tamanho do índice foi calculado por PRAGMA page_count × page_size. Todos os arquivos identificam os dados como sintéticos. O código do dashboard apenas consulta CSVs/JSONs versionados, sem executar benchmarks na nuvem.')

# Categorias preservadas, ajustando tempo e processo
cat=d.tables[2]
cat.cell(5,2).text='Duas campanhas em datas distintas, com blocos e sessões repetidos dentro de cada campanha.'
cat.cell(7,2).text='Evidência em um host Linux com dados sintéticos; não garante desempenho em aplicações reais.'

# Etapas e rastreabilidade reais (planejamento, não alega autoria)
process=d.tables[3]
process.cell(2,1).text='Campanha pontual, validações e estatística por sessão; extensão local com consultas por intervalo e inserção; CSVs e metadados.'
process.cell(3,1).text='Discussão do trade-off de leitura/escrita e ameaças à validade; dashboard Streamlit e visualizações revisadas.'
process.cell(4,1).text='Relatório no template do professor, gráficos por RQ, dashboard e código no GitHub, slides/roteiro em revisão.'
put(31,'O código e as medições foram produzidos neste ambiente de apoio computacional, não diretamente nas máquinas do trio. As issues #100–#111 registram uma divisão proposta de atividades ainda pendente de validação individual; não se atribui retrospectivamente a autoria dos dados a pessoas específicas.')
put(32,'Planejamento por sprint: S01 #100–#102, S02 #103–#105, S03 #106–#108 e entrega final #109–#111. O README e o relatório do GitHub devem apontar para a branch Laboratorio-5 e o PR #99; os artefatos novos ampliam, mas não apagam as campanhas anteriores.')
put(39,'Python 3.13.5, sqlite3 / SQLite 3.46.1; benchmarks locais reproduzíveis nas duas campanhas.')
put(40,'GitHub (issues #100–#111; branch Laboratorio-5; PR #99); o GitHub Projects v2 e o print real do Kanban permanecem pendentes de comprovação.')
put(41,'Linux x86_64, 5 CPUs lógicas; seeds 20261121 (campanha pontual) e 20261128 (extensão).')
put(42,'time.perf_counter_ns() para blocos de SELECT e transações de INSERT, excluindo preparação de parâmetros.')
put(43,'SQLite: automatic_index=OFF, cache_size=-2048, temp_store=MEMORY; na extensão synchronous=FULL. Mesmas consultas lógicas por tratamento e ordem alternada.')
put(44,'pandas, NumPy e SciPy para validação, estatística e teste dos sinais; Matplotlib para figuras do relatório; Plotly e Streamlit para exploração interativa sem benchmarking em hospedagem.')
put(45,'Arquivos: codigo/experimento_sqlite.py e analisar_resultados.py (original), benchmark_extensao.py, analise_extensao.py, gerar_graficos.py; dashboard/app.py e core.py; dados/*.csv e *.json.')
put(46,'Reprodução: instalar dependências em ambiente Python e executar benchmark_extensao.py em pasta temporária, depois analise_extensao.py e gerar_graficos.py. Não reexecutar sobre os CSVs originais sem salvar snapshot: benchmarks podem gerar números diferentes dependendo do host. Para a interface, usar streamlit run dashboard/app.py.')

# Tabela operacional das 5 RQs
metrics=[
 ['RQ','Métrica','Regra de cálculo / definição operacional','Unidade','Evidência'],
 ['RQ1','Latência por consulta','tempo_total_ms / 50 (mediana dos blocos)','ms/consulta','medicoes_blocos.csv'],
 ['RQ1','Aceleração pontual','mediana_sem / mediana_com','×','analise.json'],
 ['RQ1','Teste dos sinais','10 sinais de diferenças das medianas de sessão','p','resumo_sessoes.csv'],
 ['RQ2','Latência por intervalo','tempo_total_ms / nº SELECT; 5 níveis de seletividade','ms/consulta','medicoes_intervalos.csv'],
 ['RQ2','Aceleração e IC','razão das medianas; bootstrap por sessão (20 mil)','×','analise_extensao.json'],
 ['RQ3','Tempo por lote','BEGIN + 150 INSERTs + COMMIT','ms/lote','medicoes_insercoes.csv'],
 ['RQ3','Sobrecusto relativo','100 × (mediana_com / mediana_sem − 1)','%','analise_extensao.json'],
 ['RQ4','Espaço extra','(pages_after − pages_before) × page_size','bytes','metadados.json'],
 ['RQ5','Plano','SQL EXPLAIN QUERY PLAN; tipo SCAN/SEARCH','nominal','metadados_extensao.json'],
]
tablefill(d.tables[4],metrics)

put(50,'Inovação 1: introduzimos a RQ2, medindo diferentes seletividades de 0,1% a 100%, para localizar o ponto em que o índice deixa de compensar. Inovação 2: incluímos a RQ3 sobre escrita transacional e custos de manutenção do índice, não contemplada pela simples busca pontual. Inovação 3: implementamos o dashboard Streamlit, com filtros por perfil de consulta, gráficos pareados e simulador de custo-benefício baseado nos CSVs e sem execução de SQL na hospedagem.')
put(51,'Inovação metodológica: mantivemos chaves idênticas, alternância de ordem, validação de resultado SQL e inferência no nível da sessão. O painel permite investigar as evidências e não apenas observar uma média; o simulador calcula leituras × (sem − com) menos inserções × (tempo do lote com − sem)/150. É uma extrapolação linear e exclui o custo de construção do índice, concorrência e alterações de infraestrutura. Os resultados dessas inovações estão discutidos na seção 4.')

put(54,'Campanha A (21/11/2026): duas tabelas de 60 mil linhas; 10 sessões; 80 pares de blocos; 160 linhas CSV; 4 mil consultas pontuais por tratamento. Campanha B (28/11/2026): 600 medições de consultas por intervalo (300 pares) e 160 medições de transações de inserção (80 pares); 12 mil INSERTs por tratamento. Não há dados pessoais, perdas de registros ou pares incompletos nos arquivos conferidos.')
put(55,'O piloto preliminar continua separado da campanha A. Na campanha B, as consultas foram agregações SUM(LENGTH(valor)) para faixas de 60 a 60 mil registros; na escrita, as duas tabelas receberam as mesmas linhas e a igualdade de resultados/quantidades foi validada. Cada campanha registra versão, semente, SQL, quantidade e parâmetros em JSON; os dados não representam carga real de usuários.')

# Seção de resultados com 6 figuras: RQ1, RQ2 (2), RQ3, RQ4, RQ5
put(57,'RQ1 — Quanto a busca pontual acelera com o índice? As dez sessões foram comparadas em pares, exibindo ambos os tempos em eixo logarítmico.')
replacepic(58,'01_busca_pontual_pareada.png');put(59,'Figura 1. Busca pontual: tempos por sessão em escala log, sem ocultar o cenário de menor latência.')
replacepic(60,'02_intervalos_aceleracao.png');put(61,'Figura 2. RQ2: aceleração por seletividade; 1× é o ponto de equivalência descritiva.')
replacepic(62,'03_intervalos_latencia.png');put(63,'Figura 3. RQ2: latência mediana em milissegundos para cinco faixas de consulta.')
put(64,'RQ3 — Qual o custo adicional da indexação nas inserções?')
replacepic(65,'04_insercoes_pareadas.png');put(66,'Figura 4. Custo de lotes com 150 inserções + COMMIT, apresentado por sessão.')
put(67,'RQ4 — Qual espaço o índice acrescenta? A variação mensurada foi de 644 KiB.')
replacepic(68,'05_armazenamento.png');put(69,'Figura 5. Espaço original e espaço extra do índice, em KiB.')
# Inserir RQ5 e figura após figura 5, antes de 4.3.
heading=P[70]
p=heading.insert_paragraph_before('RQ5 — O plano do SQLite mudou com o índice?')
p.style=d.styles['Normal']
extra_img=heading.insert_paragraph_before()
extra_img.alignment=WD_ALIGN_PARAGRAPH.CENTER
extra_img.add_run().add_picture(str(ROOT/'graficos'/'06_plano_execucao.png'),width=Inches(6.25))
c=heading.insert_paragraph_before('Figura 6. Mecanismo SQL: varredura SCAN versus pesquisa SEARCH USING INDEX.')
c.style=d.styles['Caption'] if 'Caption' in d.styles else d.styles['Normal']

put(72,'RQ1: a mediana das médias por bloco foi de 2,10297 ms sem índice e 0,006355 ms com índice: razão de 330,9× e redução descritiva de 99,70% para busca pontual. A diferença não é um ganho de throughput nem uma promessa de aplicativo real. Os valores são de 21/11/2026 e não foram combinados com a coleta ampliada.')
put(73,'As dez sessões da busca pontual favoreceram o índice; o teste dos sinais unilateral deu p=0,00097656 (α=0,05), rejeitando H₀ para essa comparação local. O IC bootstrap de 95% para razão das medianas por sessão foi aproximadamente 320,4× a 355,4×. Sessões sequenciais no mesmo host não oferecem amostragem de máquinas distintas; a evidência é local.')
put(74,'RQ2: nos intervalos de 0,1% e 1%, o índice apresentou acelerações medianas descritivas de 52,7× e 8,4×. Em 10%, a diferença foi pequena, cerca de 2% (8 das 10 sessões favorecendo o índice; p unilateral exploratório=0,0547, acima de α=0,05). Esse resultado não sustenta evidência inferencial suficiente para superioridade no teste escolhido.')
put(75,'Em 50% e 100%, as medianas por bloco foram, respectivamente, 3,551 vs 12,575 ms e 4,453 vs 25,044 ms (sem vs com). Nessa consulta agregada, usar o índice foi cerca de 3,5× e 5,6× mais lento. A seletividade afeta a vantagem; resultados opostos não podem ser descartados porque contrariam uma expectativa inicial. As cinco comparações são exploratórias e não ajustadas para múltiplos testes.')
put(76,'RQ3: na inserção de lotes com 150 registros e COMMIT, a mediana de 80 blocos foi 1,167 ms sem índice e 1,312 ms com índice, sobrecusto de 12,4%. Nas dez sessões, a mediana com índice foi maior (p unilateral dos sinais=0,00097656); também aqui, são dados locais, e o resultado depende do tipo de transação e do meio de armazenamento.')
put(77,'RQ4: a criação do índice na base inicial acrescentou 161 páginas de 4.096 bytes: 659.456 bytes = 644 KiB. Esse é o espaço medido apenas para a estrutura secundária, não um custo universal por registro. A tela de armazenamento usa uma barra empilhada para destacar a parcela adicional sem esconder o restante do arquivo.')
put(78,'RQ5: o EXPLAIN QUERY PLAN mostrou SCAN pedidos_sem sem índice e SEARCH pedidos_com USING INDEX idx_chave_pedidos_com (chave=?) para a busca seletiva. A consulta por intervalos usa BETWEEN; o índice pode continuar selecionado pelo plano mesmo quando se torna mais lento por exigir muitos acessos à tabela. A interpretação deve considerar seletividade e custo por consulta.')
put(79,'O simulador do Streamlit é um apoio didático: quantidade hipotética de consultas × diferença de latência da faixa selecionada menos quantidade de inserções × diferença média por registro derivada do lote de 150. Ele não mede cenários de produção e não inclui o custo inicial de CREATE INDEX, mudanças de cache, concorrência, hardware ou tamanho de tabelas ao longo do tempo; assim, não deve ser utilizado como recomendação automática de negócio.')
put(80,'Do ponto de vista de uma consultoria de engenharia de software, o resultado recomenda identificar consultas críticas e frequência real de leituras versus escritas, medir seletividades com dados representativos, conferir EXPLAIN QUERY PLAN, e testar alternativas sob carga controlada antes de adotar índices. Uma melhoria pode exigir cobrir a consulta por índice ou reescrever o SQL em vez de simplesmente adicionar uma B-tree.')
put(81,'Ameaças: validade de conclusão (10 sessões e medidas sequenciais); interna (cache e variação da CPU); construto (busca pontual e agregação SQL não são todos os usos do SQLite; tempo por lote inclui COMMIT); externa (um host Linux e dados sintéticos). Outras ressalvas: comparações múltiplas exploratórias e ausência do custo de criação de índice. A tabela abaixo detalha mitigadores e limites.')
put(82,'Ética e segurança: o benchmark não solicita dados reais nem sobrecarrega serviços de terceiros. Os CSVs sintetizados e scripts estão no repositório; o dashboard não executa benchmarks na hospedagem. Isso impede que leitores confundam uma medição de nuvem Streamlit com o ambiente de avaliação de desempenho.')

put(84,'RQ1: houve ganho expressivo para a busca pontual, com mediana de 330,9× na razão de medianas de blocos. RQ2: consultas com baixa seletividade foram beneficiadas, mas o cenário com índice tornou-se mais lento quando o intervalo cobriu 50–100% da tabela. Isso evidencia que a vantagem da indexação depende do padrão de acesso, não apenas da existência de um índice.')
put(85,'RQ3: a manutenção do índice acrescentou aproximadamente 12,4% ao tempo mediano de lotes de inserção na campanha ampliada. RQ4: a estrutura ocupou 644 KiB adicionais para a base inicial de 60 mil registros. RQ5: o plano SQL confirmou a distinção SCAN/SEARCH USING INDEX. As análises exploratórias foram acompanhadas de avaliações pareadas, inferência por sessão e limites de generalização.')
put(86,'O dashboard Streamlit complementa, mas não substitui, este relatório obrigatório. Ele oferece comparações por faixa de seletividade, visualização dos pares de sessão, arquivos para auditoria e simulações de cenários hipotéticos de leitura e escrita. O trabalho conserva a seção de inovação prevista no template do professor, sem alterar o formato da entrega.')
put(87,'Recomendações acionáveis: medir o perfil de consultas da aplicação; verificar seletividade e planos SQL; fazer benchmark com dados representativos; contabilizar os custos em inserções e armazenamento; testar em hardware e volume próximos aos reais antes do deploy. Trabalhos futuros: medir criação de índices, consultas com múltiplas colunas, UPDATE/DELETE, concorrência, WAL e diferentes versões do motor.')
put(88,'Pendências de entrega não inferidas: aprovação do trio; confirmar exclusividade do SQLite; preencher nomes completos e prazo; criar ou comprovar o GitHub Projects com WIP aplicado, estados reais e screenshot; associar responsáveis reais às issues e revisar o PR. As medições desta versão vieram do ambiente de apoio computacional e não devem ser atribuídas sem evidência pessoal aos estudantes.')

put(95,'[6] Grupo Lab05. Dados: medicoes_blocos.csv (21/11), medicoes_intervalos.csv e medicoes_insercoes.csv (28/11), JSONs de análise e scripts reprodutíveis, biblioteca SQLite 3.46.1; dados sintéticos locais.')
# tabela 5 antiga: resumo do RQ1 permanece explicitamente assim
# tabela 6 ameaças: atualizar conclusões para extensão
v=d.tables[6]
v.cell(1,2).text='Mediana por sessão e teste dos sinais; dependência possível de sessões sequenciais e testes múltiplos não corrigidos.'
v.cell(2,2).text='Ordem alternada e mesmas condições; cache, CPU compartilhada e expansão de tabela ao longo de lotes podem afetar tempos.'
v.cell(3,2).text='Consulta pontual, intervalos agregados e lotes de 150 INSERTs não representam todas as operações SQL e incluem Python/COMMIT.'
v.cell(4,2).text='Linux com dados sintéticos, sem concorrência nem serviço real; validação em carga real permanece necessária.'

# Nome do arquivo, metadados e limpeza de sobreposição
OUTPUT.parent.mkdir(exist_ok=True)
d.core_properties.title='Lab05 — SQLite: Impacto e custos da indexação | Modelo de Relatório do Professor'
d.core_properties.subject='Relatório de Laboratório de Experimentação de Software — RQ1 a RQ5'
d.save(OUTPUT)
print(OUTPUT, OUTPUT.stat().st_size, 'bytes,',len(d.inline_shapes),'figuras')
