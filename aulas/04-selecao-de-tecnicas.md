# Seleção de técnicas de avaliação

**Professor:** Lucas Mello Schnorr — Análise de Desempenho

As técnicas são modelagem analítica, simulação e medição. A comparação qualitativa apresentada nos slides:

| Critério | Modelagem analítica | Simulação | Medição |
|---|---|---|---|
| Estágio do ciclo de vida | Qualquer | Qualquer | Após protótipo |
| Tempo necessário | Pequeno | Médio | Variável |
| Ferramentas | Analistas | Linguagem computacional | Instrumentação |
| Precisão típica | Baixa | Moderada | Variável |
| Avaliação de trade-offs | Fácil | Moderada | Difícil |
| Custo | Pequeno | Médio | Alto |
| Aceitação dos resultados | Baixa | Média | Alta |

A precisão é difícil de obter com qualquer técnica; precisão e correção das conclusões são conceitos distintos.

## Critérios de escolha

- **Ciclo de vida:** medição requer protótipo; modelos/simulação podem ser usados antes. São mais convincentes quando apoiados por medições anteriores.
- **Tempo:** modelos analíticos costumam ser rápidos; simulações podem demorar; duração de medições varia.
- **Ferramentas e experiência:** modelagem exige habilidades específicas (p.ex. filas), simulação exige linguagem/técnicas e medição exige instrumentação. Preferências ou falta de conhecimento podem enviesar a escolha; confira também se ferramentas existem.
- **Precisão:** modelos analíticos assumem simplificações; simulação pode representar mais detalhes; medição pode variar de muito precisa a irrelevante ao ambiente estudado.
- **Trade-offs:** modelos facilitam entender efeitos de parâmetros; simulações exploram espaço de parâmetros, embora a interpretação possa ser difícil; medições podem ser contaminadas por mudanças aleatórias do ambiente.
- **Custo:** modelagem usa sobretudo tempo do analista; simulação é útil para sistemas caros ou configurações virtuais; medição requer equipamentos e tempo.
- **Aceitação:** dados medidos são frequentemente mais persuasivos. Resultados analíticos podem gerar ceticismo, então valide técnicas novas com simulação ou medições.

## Validação e combinação

Até validação, resultados de avaliação são suspeitos. Valide modelos analíticos, simulações e medições com uma das outras técnicas sempre que possível; medições também têm erros e bugs. A intuição especializada ajuda a detectar resultados contraintuitivos, mas não substitui validação.

Combinações possíveis: modelo analítico + simulação; medição + simulação. O uso sequencial também é útil: o modelo determina intervalos de parâmetros e a simulação os refina, reduzindo execuções.

**Referência:** Raj Jain, *The Art of Computer Systems Performance Analysis*, cap. 3, Wiley, 1991.
