# Etapa 2 — regras preliminares de comparação

## Objetivo

Comparar versões de HiGHS, CBC e GLPK ao resolver as mesmas instâncias de Set Covering, sem ocultar soluções não provadas, timeouts ou falhas. Estas regras são a proposta para o piloto; valores dependentes da máquina, em especial o limite de tempo, serão fechados depois do piloto e registrados antes da coleta comparativa final.

## Unidade e condições de comparação

- Uma observação corresponde a uma execução de **solver × versão × instância × repetição**.
- Usar a mesma formulação matemática, objetivo, arquivo de instância e critério de parada para todas as versões. Registrar formato, conversão, opções, threads e seed quando aplicáveis.
- Medir tempo de parede desde o início do processo do solver até a saída. Usar o mesmo limite de tempo de parede para todas as células do experimento; determinar seu valor no piloto e antes de iniciar a comparação final.
- Aplicar limite estrito com um watchdog externo no harness, além de passar limite nativo ao solver quando disponível. O piloto GLPK 5.0 excedeu ligeiramente o `--tmlim 60`; guardar e distinguir tempo observado, limite externo, razão de parada e código de saída.
- Registrar, quando disponíveis e com definição documentada: tempo de CPU, melhor solução inteira (incumbent), melhor limite dual, gap reportado pelo solver, nós de busca, uso máximo de memória e motivo de término. Medidas internas com semânticas diferentes são diagnósticas e não serão tratadas automaticamente como diretamente comparáveis.

## Categorias de resultado

Cada execução deve receber exatamente um estado principal, com os campos brutos preservados:

| Estado | Regra de classificação |
|---|---|
| `optimal` | O solver termina declarando otimalidade/prova de ótimo. Registrar objetivo e certificado/status disponível. |
| `feasible_limit` | Existe solução viável, mas o solver para sem provar ótimo por limite de tempo ou outro limite de recursos. Registrar incumbent, limite dual e motivo. |
| `timeout_no_solution` | O limite de tempo é atingido sem solução viável conhecida. |
| `infeasible` | O solver prova inviabilidade. Como as instâncias selecionadas são benchmarks de Set Covering viáveis, investigar e validar esse resultado; não o contabilizar como sucesso. |
| `error` | Falha de execução, leitura, conversão, build, parser ou saída inválida. Preservar logs e código de saída; não converter em timeout ou descartar silenciosamente. |

Se o solver parar por limite de memória, interrupção ou outro limite que não seja timeout, preservar a causa em campo próprio e classificar como parada limitada sem prova, diferenciando-a de `timeout_no_solution`.

## Métricas e ordem de prioridade

### Primárias

1. **Taxa de prova de ótimo:** fração de execuções válidas com estado `optimal`, apresentada por instância e por combinação solver-versão. Informar o denominador e mostrar erros separadamente.
2. **Tempo até prova de ótimo:** tempo de parede para execuções `optimal`. Resumir por instância e combinação usando mediana e dispersão (por exemplo, intervalo interquartil), mostrando também cada repetição quando o número de execuções for pequeno.

Essas duas medidas são complementares: o tempo sozinho exclui ou censura casos que não provaram ótimo; a taxa de prova mostra quantos foram resolvidos dentro do orçamento.

### Secundárias

- **Qualidade do incumbent** e **limite dual** ao parar sem prova. Como as instâncias são de minimização, calcular, quando ambos existirem, o gap relativo primal-dual como `(incumbent - limite_dual) / abs(incumbent)`. Preservar também os valores originais e o gap relatado pelo solver; confirmar convenção e sinal no piloto.
- Para `scp41` e `scpa1`, comparar o objetivo do incumbent com o ótimo de referência publicado. Para `scpnre1`, a referência OR-Library é heurística, não certificado de ótimo; identificá-la como tal e não chamá-la de gap para ótimo.
- Tempo de CPU, nós e pico de memória, se coletados de modo confiável. Reportá-los por instância e sem misturá-los ao critério primário.

## Timeouts e agregação

- Um timeout é uma observação censurada: o tempo real necessário para terminar/provar pode exceder o limite. Registrar o limite e o estado; não substituir o tempo observado pelo timeout como se fosse tempo de conclusão.
- Não misturar erros e inviabilidade com tempos de sucesso. Mostrar contagens de cada estado junto das métricas de tempo.
- Não usar média geométrica deslocada como resultado primário no piloto. Ela requer uma regra de deslocamento e tratamento dos timeouts que pode alterar a ordenação dos solvers. Se for exigida ou útil para a submissão, definir e justificar essa regra antes da análise final, apresentar a fórmula e acompanhar o agregado com resultados por instância e taxa de prova de ótimo.
- Comparações de tempo direto devem usar o mesmo conjunto de instâncias/repetições que cada solver efetivamente provou; declarar qualquer subconjunto comum. Nunca interpretar apenas esse subconjunto como desempenho geral se os demais status diferirem.

## Repetições e incerteza

O piloto verifica variabilidade e determinismo. A quantidade final de repetições fica pendente até observar custos e variabilidade no piloto. Se houver repetições, aleatorizar a ordem das execuções, registrar seeds e condições do ambiente; execuções que compartilham estado ou sofreram interferência não devem ser consideradas réplicas independentes sem justificativa. Reportar dispersão, não só média.

## Validação do cálculo e limites

- Validar que todos os solvers resolvem a mesma formulação e que objetivos de soluções viáveis coincidem quando representam a mesma seleção de conjuntos.
- Testar parser/status contra logs conhecidos, incluindo término ótimo, timeout com incumbent, timeout sem incumbent e erro.
- Comparar valor ótimo com a referência conhecida apenas nas instâncias com ótimo publicado. Um incumbent igual a uma referência heurística não prova otimalidade.
- Os três casos escolhidos não isolam tamanho, densidade e estrutura da instância. Conclusões serão limitadas a essas instâncias e versões; não generalizar para toda a classe Set Covering.

## Decisões ainda necessárias após o piloto

- Limite de tempo e, se pertinente, limites de memória e threads.
- Número de repetições e política de seeds.
- Se alguma métrica secundária não estiver disponível de modo confiável para os três solvers, removê-la da comparação direta, mantendo os logs brutos e explicando a limitação.
- Necessidade e regra prévia de qualquer agregado, inclusive média geométrica deslocada.
