# Programação literária e caderno de laboratório

**Professor:** Lucas Mello Schnorr — Análise de Desempenho de Sistemas Computacionais

## Relatos de pesquisa: IMRAD

- **Introdução:** por que o estudo foi feito? Qual pergunta, hipótese ou objetivo?
- **Métodos:** quando, onde e como? Que materiais, hardware e configuração?
- **Resultados:** que resposta foi encontrada? Apresente resultados úteis em ordem lógica e sintética.
- **Discussão:** o que os resultados implicam, como se relacionam a outros estudos, quais vieses/limitações existem e quais próximos passos são possíveis?

Essa organização facilita revisões da literatura e a comunicação. Relatórios de algumas páginas devem incluir resumo/abstract.

## Caderno de laboratório

Registre hipóteses e raciocínio, experimentos (incluindo tentativas falhas ou ambíguas), interpretação inicial, tarefas e melhorias. Combine:

1. Informações gerais e convenções de organização.
2. Comandos comuns e instruções para preparar experimentos (clone, ambiente, máquinas, compilação).
3. Resultados organizados por data ou por campanha de experimentos.

Mantenha anotações frequentes: escreva o que está fazendo, registre TODOs rapidamente durante o trabalho, use tempos de espera para detalhar procedimentos e faça revisão diária/semanal. Ao fim do dia, resuma em poucas linhas o que fez, dificuldades e aprendizados.

Prefira texto simples e estrutura hierárquica para o caderno. Wikis ajudam colaboração; blogs são úteis para compartilhar, mas podem ser menos eficazes como diário de laboratório. Sempre forneça ligações para os dados brutos.

## Código e dados

- Use controle de versão para dados e processo; plataformas em nuvem de versionamento são úteis, embora arquivos grandes exijam soluções específicas.
- Armazene dados brutos e metadados, preferencialmente em CSV legível por máquina.
- Evite manipulação manual de dados e testes estatísticos; use R, Python ou outro software livre para processar dados e produzir relatórios completos.

## Programação literária

Donald Knuth descreve a explicação da lógica de um programa em linguagem natural entrelaçada com trechos de código. Um documento fonte pode gerar uma versão legível por pessoas e outra executável por computadores.

Ferramentas citadas:

- **Org-mode/Babel:** texto puro, blocos em várias linguagens e sessões; exporta para HTML, PDF/LaTeX, ODT e slides.
- **Jupyter/IPython:** opção prática para usuários Python, em formato web.
- **R Markdown/Sweave/KnitR:** opção para R, por exemplo com RStudio.

O mesmo documento pode reunir notas, código, dados, resultados, figuras e interpretação, facilitando a reprodução da análise. Os slides também listam atalhos de Emacs/Org-mode: `C-g` interrompe, `C-_` desfaz, `Tab` recolhe/expande, `C-c C-c` executa ação contextual, `C-c C-e` exporta, `C-c c` captura e `C-c C-t` alterna TODO/DONE.

## Referências e links citados

O material menciona um diário de doutorado em Git/Org-mode, configuração de Emacs, scripts para reunir resultados e experimentos em Org-mode; os links detalhados estavam no slide 12, mas não foram incluídos na transcrição fornecida.
