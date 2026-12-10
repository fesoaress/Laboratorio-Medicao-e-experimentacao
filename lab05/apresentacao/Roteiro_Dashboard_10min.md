# Lab05 — Roteiro de apresentação (10 minutos)

**Demonstração pelo dashboard Streamlit, sem depender de slide estático.** Os números abaixo são medições locais e não representam produção.

### Islayder — 3 minutos: problema, cenário e método

Apresentar o SQLite como software real e a pergunta central: quando um índice reduz o tempo de consulta e quando seu custo de manutenção não compensa? Diferenciar as campanhas: busca pontual de 21/11, e extensão de intervalos/inserções de 28/11. Explicar as duas tabelas com 60 mil registros sintéticos, diferenças entre com/sem índice, perguntas RQ1 a RQ5, pares de sessões e controles de validade. Abrir a aba Panorama.

### Vinícius — 3min30s: instrumentação e resultados de leitura

Na aba Busca pontual, comentar a razão ~330,9× e a diferença SCAN vs SEARCH USING INDEX. Na aba Consultas por intervalo, usar o seletor de 0,1%, 1%, 10%, 50%, 100%. Em 0,1% há grande benefício (52,7×); em 10% é quase neutro, sem evidência inferencial suficiente para ganho no teste unilateral exploratório (p=0,0547); em 50% e 100% o índice fica mais lento. Justificar a agregação SQL para evitar o custo de transferir milhares de linhas ao Python.

### Fernanda — 3min30s: custo, discussão e conclusão

Na aba Custo de inserção, mostrar o acréscimo de ~12,4% no tempo de transações com 150 INSERTs + COMMIT, e o custo de 644 KiB para criar índice na tabela inicial. Demonstrar o simulador com perfis hipotéticos de leitura/inserção; ressaltar que é projeção linear sem custo inicial do CREATE INDEX, concorrência ou previsão de produção. Encerrar com ameaças à validade e recomendação: identificar workload real, medir, inspecionar planos e comparar os dois tratamentos antes de decidir.

**Perguntas frequentes:** (i) Por que duas campanhas? A extensão foi feita posteriormente e não misturamos seus tempos absolutos. (ii) Por que teste por sessão? Evitar pseudorreplicação. (iii) Por que 10% não foi significativo? p unilateral 0,0547 > 0,05, com pequeno efeito observado. (iv) Esses dados são de produção? Não, SQLite local e dados sintéticos. (v) O índice sempre ajuda? Não, depende do perfil de consulta, de escrita e seletividade.
