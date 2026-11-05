# Metodologia científica e avaliação empírica

**Professor:** Lucas M. Schnorr — PPGC/INF/UFRGS

## Temas do curso

Pesquisa reprodutível cruza metodologia, estatística, análise/visualização, gestão de dados, epistemologia, integridade científica, ética, observação e experimentação. Entre os tópicos listados estão intervalos de confiança e p-values, modelos lineares/seleção, abordagens frequentistas e bayesianas, testes e inferência, R/Python, tidyverse, licenças/metadados, medição/rastreamento, modelagem e projeto de experimentos.

## Por que registrar o trabalho

Histórias comuns incluem não lembrar parâmetros, não conseguir reproduzir uma figura pedida em revisão, resultados que mudam após atualizar o computador, código que falha em outra máquina, dependências incompatíveis, dados perdidos, versão errada do código, software não publicado, autor que saiu e restrições comerciais ou institucionais.

A pesquisa computacional moderna tem cadeias extensas entre observações brutas e conclusões. Computadores também introduzem riscos: erros de planilha, conversões automáticas de dados (p.ex. datas ou notação científica), pilhas de software complexas, bugs e resultados dependentes de hardware. Algoritmos também dependem das cargas reais escolhidas, e computação paralela pode ter reprodutibilidade numérica limitada por aproximações e não determinismo.

## Pesquisa reprodutível como cadeia

Rastreie a pergunta, protocolo e projeto experimental, código de experimento, dados medidos, processamento, resultados analíticos, sumários numéricos, figuras/tabelas e texto. Preserve código, ambiente e dados ao longo da cadeia.

Melhorias envolvem:

1. Acesso e documentação de dados.
2. Rigor metodológico e treinamento estatístico.
3. Práticas de engenharia de software (integração contínua, revisão, controle de ambiente, análise numérica).
4. Incentivos para compartilhar e verificar trabalho.

Transparência aumenta a chance de encontrar erros. O material propõe notebooks, software público, boas práticas de engenharia, ambientes controlados, plataformas de experimentação, arquivos duráveis e avaliação de artefatos.

## Ferramentas e práticas citadas

- Jupyter/IPython: texto, código, equações e visualizações no mesmo documento.
- VisTrails: proveniência e workflows.
- Sumatra: registro de experimentos, dependências, plataforma, tempo e alterações de código.
- Org-mode/Emacs: diário cronológico, código executável, metadados experimentais e artigos derivados.
- Containers (Docker/Singularity), ReproZip, Pipenv, Spack, Guix/Nix: controle de ambiente.
- Workflow engines: Taverna, Galaxy, Kepler, VisTrails; ferramentas de experimentação distribuída incluem Expo, XPflow, Execo, Plush, OMF e Splay.
- Dados/código: página institucional, arXiv/HAL, GitHub/GitLab, Figshare, Zenodo; considere limites, preservação, versionamento e URLs quebradas.
- Iniciativas: avaliação de artefatos, badges, open review e periódicos orientados a reprodutibilidade.

## Mudanças de prática

O manifesto WSSSPE citado recomenda ensinar reprodutibilidade, versionar código e escrita, verificar/validar, compartilhar dados/scripts/figuras sob licença apropriada, publicar preprints, liberar código, declarar reprodutibilidade e manter presença web atualizada. Também recomenda formação em estatística, método experimental e desenho de experimentos.

O material encerra defendendo formação, infraestrutura e mudanças culturais para que pesquisas sejam auditáveis, reutilizáveis, mais sólidas e visíveis.

## Referências mencionadas

- J. P. Ioannidis, “Why Most Published Research Findings Are False”, PLoS Medicine, 2005.
- Collberg et al., *Measuring Reproducibility in Computer Systems Research*: http://reproducibility.cs.arizona.edu/.
- R. D. Peng, palestra sobre pesquisa reprodutível (2014).
- MOOC *Reproducible Research: Methodological principles for a transparent science* (Learning Lab; materiais em francês com legendas em inglês).
