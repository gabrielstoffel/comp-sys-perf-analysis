# Etapa 2 — decisão de carga: instâncias de Set Covering

## Decisão atual

O piloto usará três instâncias públicas da coleção de Set Covering da OR-Library, mantida por J. E. Beasley:

| Instância | Dimensões (linhas × colunas) | Papel no piloto |
|---|---:|---|
| [`scp41`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scp41.txt) | 200 × 1.000 | Menor escala; verificar leitura, formulação e execução básica |
| [`scpa1`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpa1.txt) | 300 × 3.000 | Escala intermediária |
| [`scpnre1`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpnre1.txt) | 500 × 5.000 | Maior escala deste recorte |

Usar exatamente os mesmos arquivos e a mesma formulação matemática para HiGHS, CBC e GLPK. O piloto deve validar a interpretação da entrada, o objetivo, as restrições, o estado de término e a comparação dos valores objetivo. Se for necessária conversão de formato, preservar os arquivos de origem, automatizar a conversão e validar que ela não altera a instância.

Os três arquivos foram obtidos e armazenados sem alteração em [`../data/raw/orlib/`](../data/raw/orlib/); as somas SHA-256 estão em [`../data/raw/orlib/SHA256SUMS`](../data/raw/orlib/SHA256SUMS). As dimensões observadas conferem com a tabela acima.

## Justificativa

- A OR-Library é uma coleção pública estabelecida, com descrição dos conjuntos e do formato dos arquivos na [página oficial de Set Covering](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html).
- As três instâncias fornecem um recorte pequeno e manejável com dimensões crescentes, adequado para um primeiro teste de ponta a ponta. A escolha por dimensão **não presume** que a dificuldade de solução cresça monotonicamente; isso será observado no piloto.
- A página da coleção informa valores ótimos para os arquivos associados ao artigo de Beasley de 1987. Assim, `scp41` e `scpa1` permitem conferir soluções contra referências conhecidas. Para os arquivos do artigo de 1990 (incluindo `scpnre1`), a página cita valores heurísticos, não ótimos; não os tratar como prova de ótimo.
- Um conjunto fixo de instâncias torna a comparação entre versões mais controlada e evita acrescentar, nesta etapa, o custo de gerar e validar dados sintéticos.

## Fora do recorte inicial

- **Instâncias ferroviárias (`rail*`):** ficam para uma possível extensão. A OR-Library as descreve como casos reais de grande porte e documenta um formato de arquivo diferente do formato das outras instâncias; incluí-las agora exigiria trabalho adicional de conversão e validação.
- **Instâncias sintéticas:** não serão geradas no piloto. Portanto, o estudo inicial não fará afirmações causais separadas sobre densidade ou outros parâmetros gerados de forma controlada.
- **Cobertura exaustiva do benchmark:** três casos não representam toda a coleção. Os resultados devem ser apresentados como piloto neste recorte, sem generalizar para todas as instâncias de Set Covering.

## Procedência e validação a registrar

1. Baixar os arquivos diretamente da OR-Library e guardar os originais sem alteração.
2. Registrar URL, data de obtenção e SHA-256 de cada arquivo.
3. Registrar qualquer conversão para MPS ou outro formato, incluindo o script e a validação dos dados convertidos.
4. Conferir dimensões e consistência da cobertura; documentar solver, versão, build, parâmetros, status, objetivo e limite de tempo em cada execução.
5. Consultar e registrar as referências de solução publicadas, distinguindo valor ótimo conhecido de valor heurístico.

## Fontes

- J. E. Beasley, [OR-Library — Set covering](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html): famílias, formato, referências de solução e observação de que os arquivos ferroviários usam formato próprio.
- Arquivos originais: [`scp41.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scp41.txt), [`scpa1.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpa1.txt), [`scpnre1.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpnre1.txt). As dimensões estão nas primeiras linhas dos respectivos arquivos.
