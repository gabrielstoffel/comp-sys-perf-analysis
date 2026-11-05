# Medição e monitoração

**Professor:** Lucas Mello Schnorr — Análise de Desempenho

## Finalidade e termos

Monitores observam atividades, coletam estatísticas, analisam e exibem resultados; alguns detectam problemas. Programadores otimizam segmentos frequentes; administradores medem utilização/gargalos; analistas caracterizam workloads e planejam capacidade; modeladores identificam parâmetros e validam modelos. Monitorar é o primeiro passo da medição.

- **Evento:** mudança de estado (troca de contexto, busca em disco, chegada de pacote).
- **Trace/rastro:** eventos com tempo, tipo e parâmetros.
- **Overhead:** recursos consumidos pela monitoração; tente mantê-lo baixo.
- **Domínio:** conjunto de atividades observáveis.
- **Taxa de entrada:** frequência máxima de eventos (rajada ou sustentada).
- **Resolução:** granularidade temporal/espacial.
- **Largura de entrada:** bits registrados por evento; com a taxa define armazenamento.

## Classificação

- Implementação: software, hardware, firmware ou híbrida.
- Acionamento: dirigido a eventos (barato se raros, caro se frequentes) ou timer/amostragem (adequado a eventos frequentes, resolução depende da frequência).
- Método: contagem, temporização, tracing/logging ou amostragem.
- Exibição: online ou batch. Exemplo combinado: híbrido–amostragem–batch.

## Monitores de software e hardware

Monitores de software servem a SO, redes e bancos, mas cada ativação executa instruções; são adequados a baixa taxa. Exemplo dos slides: 100 instruções/evento em máquina 1 MIPS equivalem a 0,1 ms/evento; manter overhead de 1% implica ativação espaçada, taxa inferior a 100 eventos/s. Tracing de instruções pode ter alto overhead, especialmente em simuladores onde o sistema para.

Projeto de software: traps, modo trace, interrupções de timer; buffers dimensionados para equilibrar escrita e memória, buffers em anel, política de overflow e registro de overflow de contadores. Compressão economiza armazenamento mas custa processamento. Controle on/off e condições reduzem impacto. Prioridade depende do risco de interferência e da urgência do evento.

Monitores de hardware podem usar sondas/contadores externos ou recursos internos. Têm potencial de baixa intrusão e altas taxas/resolução, mas custo e dependência do hardware. PAPI apresenta contadores normalizados (cache misses, branch mispredictions, FLOPs, ciclos); eventos disponíveis e variabilidade mudam entre arquiteturas e execuções.

A tabela dos slides compara hardware/software (taxa, resolução, capacidade, largura, overhead e custo), advertindo que é controversa e dependente do sistema.

## Monitoração distribuída

Ambientes distribuídos precisam de coordenação, concorrência, observação em múltiplos nós e sincronização de relógios. Camadas:

1. **Observação:** observadores locais coletam dados brutos.
2. **Coleta:** coletores agregam dados de observadores.
3. **Análise:** estatística e sumarização.
4. **Apresentação:** relatórios, painéis e alarmes.
5. **Interpretação:** pessoa/sistema especialista aplica regras e tendências.
6. **Console:** interface de controle/observação.
7. **Gerenciamento:** decide e modifica configurações.

Mecanismos de observação: espionagem passiva do barramento/rede, instrumentação explícita (tracepoints/hooks/contadores) e probing com requisições de teste. Combinação cobre atividades observáveis.

Coletores podem receber publicação dos observadores ou consultá-los (periódica/eventualmente); sistemas grandes podem agregar hierarquicamente. Timestamps devem ser comparáveis, desvios afetam agregação e causalidade; coleta independente dificulta pós-processamento. Buffers e amostragem continuam relevantes.

Decida onde processar: funções frequentes/locais no observador; análises complexas ou globais em analisadores menos frequentes. Timestamps e contagens são simples no observador; médias, variâncias e enlaces com muitos erros cabem no analisador.

## Exercício dos slides

Para tópicos de grupos (PageRank, ResNet50, Fletcher, PECores, IOPatterns, Julia vs Python, GZ, DM-Julia, UCX/OpenMPI, PCADPower, Archpelagus, KGE-Runtime, VPN, CNN-Many, SimAnalysis), discutir que monitores podem/não podem ser usados, como implementá-los, que quantidades medir e como calcular métricas.

**Referências:** Jain, cap. 7; curso de Análise de Desempenho de Programas Paralelos, Lucas Mello Schnorr, ERAD/RS 2014.
