# Erros comuns e abordagem sistemática

**Professor:** Lucas Mello Schnorr — Análise de Desempenho

## Três técnicas

- **Modelagem analítica:** representação matemática; permite insights rápidos, mas exige simplificações.
- **Simulação:** modelo que imita o sistema; permite explorar cenários, mas pode ser lenta e precisa ser validada.
- **Medição:** coleta no sistema real; pode ser precisa, porém exige sistema instrumentável, recursos e tempo.

Exemplo de “jogos de razão”: sistemas A e B têm tempos por carga (20,10) e (10,20), ambos com média 15. A razão depende da referência escolhida: comparar cada sistema com A ou B produz conclusões diferentes. Métrica, normalização e agregação mudam a história.

## Sete erros frequentes

1. **Não definir objetivos:** começar modelando/simulando sem pergunta. Entenda o sistema e formule o problema antes de escolher a técnica.
2. **Objetivos enviesados:** escolher métrica ou workload para provar que o próprio sistema vence. Isso distorce comparação e credibilidade. Atue como júri, use alternativas corretamente configuradas e dados.
3. **Abordagem não sistemática:** escolher parâmetros, fatores, métricas e cargas arbitrariamente. Processo sugerido: objetivo → parâmetros → fatores → métricas → cargas representativas.
4. **Analisar sem entender o problema:** gerar modelos/números antes de compreender a pergunta. O modelo é instrumento para responder, não o objetivo final. Invista esforço na definição do problema e do sistema.
5. **Métricas incorretas:** usar medidas fáceis, mas irrelevantes (MIPS para comparar arquiteturas diferentes, por exemplo). Selecione métricas que representem o serviço, mesmo que sejam mais difíceis de calcular.
6. **Carga não representativa:** workload de teste diverge do uso real (só um pacote, carga baixa etc.). Reproduza distribuições e evite “benchmarking games”.
7. **Técnica inadequada:** viés por familiaridade — transformar tudo em filas, simular tudo ou instrumentar tudo. A técnica errada pode inserir ou omitir fenômenos; conheça as três e escolha conforme a questão.

## Exercício: escolher a técnica

Para cada cenário, identificar restrições e técnica apropriada; perguntar se o sistema está operacional, se é possível instrumentar, quanta variabilidade/complexidade existe e se se busca entendimento rápido ou previsão precisa.

- Controle de tráfego aéreo em operação: impacto de nova rota.
- Novo processador ainda sem protótipo físico.
- Data center em funcionamento: tempo médio de resposta sob cargas diferentes.
- Rede de sensores IoT em especificação conceitual.
- Novo escalonador GPU com protótipo, mas sem hardware, sob nova carga.

## Cinco passos de avaliação

1. Definir objetivos e fronteiras do sistema.
2. Listar serviços oferecidos e resultados possíveis (corretos, incorretos, falha).
3. Escolher métricas adequadas (rede: throughput, atraso, erros; processador: tempo; escalonador: recursos; monitor: intrusão; paralelismo: aceleração).
4. Listar parâmetros: sistema (hardware/software, geralmente constantes) e entradas (requisições/dados, variam com contexto). A lista pode crescer; ela orienta dados a coletar.
5. Selecionar fatores e níveis para estudo. Comece com poucos fatores de maior impacto; amplie em fases, considerando tempo, orçamento e controle possível.

**Exemplo citado:** L. F. Millani e L. M. Schnorr, estudo de escalonamento dinâmico de frequência e trade-off tempo-energia via projeto de experimentos (Euro-Par 2016 Workshops, 2017), https://doi.org/10.1007/978-3-319-58943-5_47.

**Referência:** Raj Jain, *The Art of Computer Systems Performance Analysis*, cap. 2, Wiley, 1991.
