# Etapa 2 — decisão de carga: instâncias de Set Covering

## Decisão atual

O piloto usará cinco instâncias públicas da coleção de Set Covering da OR-Library, mantida por J. E. Beasley:

| Instância | Família | Linhas × colunas | Densidade | Não nulos | Papel no piloto |
|---|---|---:|---:|---:|---|
| [`scp41`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scp41.txt) | 4 (1987) | 200 × 1.000 | 2,0 % | 4.009 | menor escala; conferência de leitura, formulação e execução |
| [`scpa1`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpa1.txt) | A (1987) | 300 × 3.000 | 2,0 % | 18.091 | escala intermediária |
| [`scpb1`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpb1.txt) | B (1987) | 300 × 3.000 | 5,0 % | 44.921 | mesma dimensão de `scpa1`, densidade maior |
| [`scpc1`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpc1.txt) | C (1987) | 400 × 4.000 | 2,0 % | 32.041 | mesma densidade de `scpa1`, dimensão maior |
| [`scpd1`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpd1.txt) | D (1987) | 400 × 4.000 | 5,0 % | 80.143 | mesma dimensão de `scpc1`, densidade maior; instância "resolúvel porém lenta" (2ª campanha) |
| [`scpnre1`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpnre1.txt) | NRE (1990) | 500 × 5.000 | 10,0 % | 249.448 | maior escala deste recorte |

Usar exatamente os mesmos arquivos e a mesma formulação matemática para HiGHS, CBC e GLPK. O piloto deve validar a interpretação da entrada, o objetivo, as restrições, o estado de término e a comparação dos valores objetivo. Se for necessária conversão de formato, preservar os arquivos de origem, automatizar a conversão e validar que ela não altera a instância.

Os arquivos estão armazenados sem alteração em [`../data/raw/orlib/`](../data/raw/orlib/), com as somas SHA-256 em [`../data/raw/orlib/SHA256SUMS`](../data/raw/orlib/SHA256SUMS). A conversão para MPS e os hashes esperados dos modelos estão descritos em [`features/001-instances-pipeline.md`](features/001-instances-pipeline.md).

### Procedência

| Instância | Obtida em | SHA-256 do original | Conferência |
|---|---|---|---|
| `scp41`, `scpa1`, `scpnre1` | 2026-11-04 | ver `SHA256SUMS` | baixadas de novo em 2026-11-05: hashes iguais |
| `scpb1` | 2026-11-05 23:11 (-03:00) | `301b3235b29af5e20f4f4478d5e0f8a472ade9139495fb74d8a9c70811c91fc1` | duas descargas com o mesmo hash; 225.212 bytes |
| `scpc1` | 2026-11-05 23:11 (-03:00) | `2edb7c60a7b237184d2d1bd2e0548626e7cb68274fb5ed8729ff3c96274f30b4` | duas descargas com o mesmo hash; 170.051 bytes |
| `scpd1` | 2026-11-07 (-03:00) | `df385a06892e9c72f70555a08187407d38322a7b2a4a0ef8c7f8c5b0cf72a9f5` | 404.191 bytes; acrescentada para a 2ª campanha (instância intermediária de tempo) |

A OR-Library não publica hashes; os valores acima foram calculados na obtenção. Dimensões, não nulos e densidade foram contados pelo leitor do pipeline (`read_orlib`).

### Por que `scpb1` e `scpc1` (acrescentadas em 2026-11-05)

Com só três instâncias, o piloto teria um salto de dificuldade: `scp41` resolve em ≈ 0,03 s em todas as versões (perto do custo de iniciar o processo), `scpa1` em 1–9 s, e nenhuma versão resolve `scpnre1` em 60 s. Restaria uma única instância útil para tempo até o ótimo. `scpb1` e `scpc1` vêm de famílias com ótimo publicado e variam um fator de cada vez em relação a `scpa1`: `scpb1` muda só a densidade (2 % → 5 %), `scpc1` muda só a dimensão (300 × 3.000 → 400 × 4.000).

Pendências:

- **Ótimos publicados:** a lembrança é 69 (`scpb1`) e 227 (`scpc1`), de Beasley (1987); conferir no artigo antes de usá-los na verificação das soluções.
- **Dificuldade:** ainda não medida. Uma rodada de triagem (uma execução por build) deve confirmar que ficam entre 1 s e o limite de tempo. Regra definida antes da triagem: se uma delas sair dessa faixa, é substituída pela próxima instância da mesma família (`scpb2`, `scpc2`, …) que fique na faixa, e a substituição é registrada aqui.

## Justificativa

- A OR-Library é uma coleção pública estabelecida, com descrição dos conjuntos e do formato dos arquivos na [página oficial de Set Covering](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html).
- As cinco instâncias fornecem um recorte pequeno e manejável com dimensões crescentes, adequado para um primeiro teste de ponta a ponta. A escolha por dimensão **não presume** que a dificuldade de solução cresça monotonicamente; isso será observado no piloto.
- A página da coleção informa valores ótimos para os arquivos associados ao artigo de Beasley de 1987. Assim, `scp41`, `scpa1`, `scpb1` e `scpc1` permitem conferir soluções contra referências conhecidas. Para os arquivos do artigo de 1990 (incluindo `scpnre1`), a página cita valores heurísticos, não ótimos; não os tratar como prova de ótimo.
- Um conjunto fixo de instâncias torna a comparação entre versões mais controlada e evita acrescentar, nesta etapa, o custo de gerar e validar dados sintéticos.

## Fora do recorte inicial

- **Instâncias ferroviárias (`rail*`):** ficam para uma possível extensão. A OR-Library as descreve como casos reais de grande porte e documenta um formato de arquivo diferente do formato das outras instâncias; incluí-las agora exigiria trabalho adicional de conversão e validação.
- **Instâncias sintéticas:** não serão geradas no piloto. Portanto, o estudo inicial não fará afirmações causais separadas sobre densidade ou outros parâmetros gerados de forma controlada.
- **Cobertura exaustiva do benchmark:** cinco casos não representam toda a coleção. Os resultados devem ser apresentados como piloto neste recorte, sem generalizar para todas as instâncias de Set Covering.

## Procedência e validação a registrar

1. Baixar os arquivos diretamente da OR-Library e guardar os originais sem alteração.
2. Registrar URL, data de obtenção e SHA-256 de cada arquivo.
3. Registrar qualquer conversão para MPS ou outro formato, incluindo o script e a validação dos dados convertidos.
4. Conferir dimensões e consistência da cobertura; documentar solver, versão, build, parâmetros, status, objetivo e limite de tempo em cada execução.
5. Consultar e registrar as referências de solução publicadas, distinguindo valor ótimo conhecido de valor heurístico.

## Fontes

- J. E. Beasley, [OR-Library — Set covering](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/scpinfo.html): famílias, formato, referências de solução e observação de que os arquivos ferroviários usam formato próprio.
- Arquivos originais: [`scp41.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scp41.txt), [`scpa1.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpa1.txt), [`scpb1.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpb1.txt), [`scpc1.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpc1.txt), [`scpnre1.txt`](https://people.brunel.ac.uk/~mastjjb/jeb/orlib/files/scpnre1.txt). As dimensões estão nas primeiras linhas dos respectivos arquivos.
