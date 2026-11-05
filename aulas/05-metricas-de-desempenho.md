# Seleção de métricas de desempenho

**Professor:** Lucas Mello Schnorr — Análise de Desempenho

## Resultados do serviço

Um sistema pode: (1) executar corretamente; (2) executar incorretamente; (3) recusar/não conseguir executar. Exemplos: gateway que encaminha corretamente, encaminha errado ou falha; banco de dados que responde corretamente, responde errado ou fica indisponível.

- Serviço correto → métricas de velocidade.
- Serviço incorreto → confiabilidade/erros.
- Serviço indisponível → disponibilidade/falhas.

## Categorias usuais

- **Responsividade:** tempo de resposta, turnaround, reação e stretch factor.
- **Produtividade:** throughput, capacidade e eficiência.
- **Utilização:** fração do tempo em que recursos estão ocupados; recurso de maior utilização pode indicar gargalo.
- **Confiabilidade:** probabilidade/classificação de erro, tempo médio entre erros (MTBE).
- **Disponibilidade:** uptime/downtime, MTTF (tempo médio até falha).
- **Custo:** custo por unidade de produtividade, p.ex. USD por transação.

Um gateway pode ter indisponibilidade de 0,01% por falha de processador e 0,03% por falha de software. Classificar erros e modos de falha ajuda a calcular probabilidades.

## Variabilidade e escopo

Médias podem bastar, mas variabilidade também importa: alta média e alta dispersão de tempo de resposta prejudicam o usuário; mais threads em poucas CPUs podem aumentar competição e variabilidade. Métricas individuais medem utilidade por usuário (tempo de resposta, throughput); globais medem utilidade do sistema (utilização, confiabilidade, disponibilidade). Há trade-offs entre usuários.

Critérios de seleção: variabilidade baixa (menos repetições para obter confiança), não redundância (evitar medidas que expressam a mesma coisa, como fila e espera) e completude (cobrir todos os resultados). Ao comparar protocolos, throughput pode favorecer um protocolo, mas desconexões prematuras justificam uma métrica adicional de probabilidade de desconexão.

## Responsividade

Tempo de resposta vai da requisição à resposta. Em interativos, considere a última interação até a última atualização recebida; em batch, turnaround vai da submissão à conclusão. Reaction time é o tempo até o início da resposta e pode exigir instrumentação adicional.

Tempo de resposta costuma crescer com carga; analise-o junto à carga. **Stretch factor** = resposta sob uma dada carga / resposta sob carga mínima.

## Produtividade e capacidade

Throughput é taxa de requisições concluídas (requisições/s, jobs/s, transações/s, pacotes/s, bits/s etc.). Aumenta com a carga até saturação e pode até cair. **Capacidade nominal** é throughput máximo em condições ideais. **Capacidade de joelho** é o ponto antes do rápido aumento de resposta para ganhos pequenos de throughput. **Capacidade utilizável** é o throughput máximo dentro de um limite de resposta. Eficiência relaciona capacidade utilizável e nominal.

Os slides sugerem testar rede com `iperf3` e mencionam eficiência TCP próxima de 85% como exemplo, não regra universal. Para multiprocessadores, considerar strong/weak scaling (Lei de Amdahl e lei de Gustafson/Ferguson, conforme referência do slide).

## Utilização, confiabilidade e utilidade

Utilização = tempo ocupado / tempo total. Balancear recursos é desejável, embora heurísticas sejam necessárias. Para processadores, mede-se busy/idle; para memória, fração média usada no intervalo.

Disponibilidade pode ser expressa como fração de tempo disponível, distinguindo uptime/downtime. MTTF representa uptime médio, mas pode ser inadequado quando a janela de serviço é pequena.

Classificação de utilidade das métricas:

- **HB (higher is better):** throughput.
- **LB (lower is better):** tempo de resposta.
- **NB (nominal is best):** utilização pode ser ruim muito alta (respostas lentas) ou muito baixa (recursos ociosos); faixa ótima depende do cenário e pode ser HB em computação paralela limitada por CPU.

**Referências:** Jain, cap. 3, §§3.2–3.4; Scheduling Zoo, https://schedulingzoo.lip6.fr/; iPerf3, https://iperf.fr/.
