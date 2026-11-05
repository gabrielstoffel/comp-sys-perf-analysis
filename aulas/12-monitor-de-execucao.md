# Monitor de execução de programas

**Professor:** Lucas Mello Schnorr — Análise de Desempenho

Monitores de execução são ferramentas de software especializadas em observar programas para melhorar desempenho ou apoiar análise.

## Usos

- **Tracing:** caminho de execução.
- **Timing:** tempo por módulo/função/região.
- **Tuning:** localizar hotspots.
- **Verificação de assertivas:** validar relações entre variáveis.
- **Cobertura:** avaliar adequação dos testes.
- **Logs contábeis:** originalmente para cobrança, também úteis para analisar recursos.

Priorize programas críticos em tempo, executados frequentemente ou que consomem muito CPU, I/O ou tempo humano. Com computação mais barata, o tempo das pessoas pode ser o recurso mais caro.

## Decisões de projeto

1. **Unidade de medida:** módulos, sub-rotinas, instruções ou statements. Unidades menores elevam overhead; nível de instrução pode ser detalhado demais. Abstrações de linguagem e programas mistos dificultam consistência.
2. **Técnica:** tracing usa hooks/traps ou modo trace de processador (pode gerar dados demais); sampling usa timer. Amostragem por tempo de CPU registra programa enquanto executa; por tempo decorrido também pode encontrá-lo esperando I/O. Demonstrações citadas: `strace` e `gprof`.
3. **Instrumentação:** antes da compilação (manual ou source-to-source); durante compilação; após compilação no objeto antes da linkedição; após linkedição (instrumentação binária); ou em tempo de execução. Instrumentação runtime tende a ser mais leve, mas menos precisa.
4. **Relatório:** perfil ou trace.

## Saída

**Perfil:** histogramas de frequência/tempo e sumários em vários níveis (módulo → procedimento → statement). Separe tempo próprio (*self-time*) do procedimento e tempo herdado de subprocedimentos. Muitos monitores permitem ampliar/reduzir detalhe.

**Trace:** log cronológico de eventos detalhados (chamadas, entrada/saída de procedimentos, traps/falhas/exceções, estados running/waiting/resumed). Ajuda a depurar/reproduzir bugs sutis e revela caminho e timing, mas pode gerar grande volume e overhead alto.

Após identificar comportamento crítico, o analista propõe otimizações.

**Referência:** Jain, *The Art of Computer Systems Performance Analysis*, cap. 8. Os slides retomam questões da aula de medição e pedem unidade, técnica, instrumentação e tipo de relatório para cada grupo/projeto.
