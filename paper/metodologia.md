# Metodologia

O sistema tem duas fases. Na primeira, um modelo lexical (BM25) e um modelo denso (BGE-M3) procuram, cada um, os 100 artigos com maior pontuação na coleção de 10 000. As duas listas são fundidas com Reciprocal Rank Fusion (RRF). Na segunda fase, um reranker lê cada par afirmação–artigo e reordena os 100 candidatos. Os blocos A e B estudam a primeira fase; o bloco C estuda a fusão e a reordenação.

## Recuperação lexical

O BM25 foi implementado de raiz, com k1 = 1,5, b = 0,75 e o IDF do Lucene, `log(1 + (N − df + 0,5)/(df + 0,5))`. O texto passa a minúsculas e é partido em sequências de letras e dígitos. Saem as palavras de um carácter e uma lista curta de stopwords: a do inglês para os artigos e a do idioma da consulta para a afirmação (inglês quando a afirmação é traduzida). Não há stemming. Cada palavra da consulta conta uma vez, mesmo que se repita. Em caso de empate ganha o `pubkey` mais pequeno. Quando menos de cinco artigos partilham alguma palavra com a consulta, o top 5 é completado com artigos sem pontuação, para o avaliador oficial ter sempre cinco respostas; esses artigos não entram na fusão. O artigo é `título + resumo` (A1, A5 e C1) ou a representação do bloco B.

## Recuperação densa

Comparámos três modelos multilingues de embeddings: multilingual-E5-base, multilingual-E5-large e BGE-M3 (só o vetor denso). Os modelos E5 recebem os prefixos `query:` e `passage:` com que foram treinados. Afirmações e artigos são truncados a 512 tokens e os vetores são normalizados, por isso o produto interno é a semelhança do cosseno. A pesquisa é exata, sobre os 10 000 vetores, e um empate é resolvido pelo `pubkey` mais pequeno.

## Tradução e representação bilingue

As afirmações em alemão e francês foram traduzidas para inglês com MarianMT (`Helsinki-NLP/opus-mt-de-en` e `opus-mt-fr-en`, beam search com 4 feixes, no máximo 256 tokens na entrada e na saída). Há três representações da afirmação: a original (A1–A4), a tradução (A5, A6) e a bilingue, que junta a original e a tradução no mesmo texto, separadas por um espaço (A7). As afirmações em inglês ficam sempre iguais.

## Metadados

No bloco B o artigo é representado por `título + resumo` (B1), com os autores (B2), com a revista (B3) ou com os dois (B4). Os campos são juntados por esta ordem, separados por espaços e sem rótulos. O campo dos autores junta nomes e afiliações. Cada representação foi testada com BM25 e com BGE-M3 sobre as afirmações originais, como no plano.

Há duas limitações a ter em conta. Primeiro, o BM25 lê o artigo inteiro, mas o BGE-M3 trunca a 512 tokens: num artigo com um resumo longo, os autores e a revista, que vêm no fim, nunca são lidos. A análise de erros mede quantos artigos estão neste caso. Segundo, a limpeza tira as `@menções` das afirmações, mas uma menção pode ser precisamente a pista de que o bloco B precisa (`@TheLancet`, `@NEJM`). As variantes B1m–B4m repetem B1–B4 com as menções convertidas em palavras: `@TheLancet` fica `The Lancet` e `@Karl_Lauterbach` fica `Karl Lauterbach`. A menção anonimizada `@user` sai sempre.

O bloco C usa as afirmações traduzidas (BM25) e bilingues (BGE-M3), mas o bloco B usa as originais. Para saber se os metadados ainda ajudam com essas afirmações, as variantes B2t–B4t repetem B2–B4 com as afirmações de C1 e C2. (B1t seria igual a C1 e C2.)

## Fusão

C1 é o melhor BM25 (A5, afirmações traduzidas) e C2 o melhor modelo denso (A7, afirmações bilingues), os dois sobre `título + resumo`, sem metadados nem menções, como fixado depois do bloco A. O RRF dá a cada artigo a soma de `1/(60 + posição)` nas duas listas, com as 100 primeiras posições de cada uma. Muitos artigos ficam empatados: um artigo que aparece apenas numa das listas, em primeiro lugar, vale exatamente 1/61, seja qual for a lista. Os empates são resolvidos pela melhor posição no modelo denso, depois no BM25. Resolver pelo identificador do artigo, como na primeira versão, favorecia sistematicamente os identificadores pequenos.

## Reordenação

Os 100 candidatos de C3 são reordenados por dois modelos, ambos em meia precisão:

- **C4: bge-reranker-v2-m3**, um cross-encoder multilingue. A pontuação é o logit do par afirmação–artigo.
- **C5: Qwen3-Reranker-0.6B**, um modelo de linguagem usado como classificador, com o formato de conversa do modelo e o raciocínio desligado (bloco `<think>` vazio). Recebe a instrução `Given a social-media claim, retrieve the scientific paper it refers to.`, a afirmação e o artigo, e responde `yes` ou `no`. A pontuação é `log P(yes) − log P(no)`, que ordena os artigos pela probabilidade de `yes` contra `no`. Esta última conta é feita em precisão simples: em meia precisão, `P(yes)` arredonda para exatamente 1 em muitos candidatos e a ordem passa a ser decidida pelos empates.

A entrada é truncada a 512 tokens: a afirmação fica com até 256 e o artigo com o resto. No Qwen3, a instrução e o formato de conversa ocupam 73 desses tokens, por isso o artigo fica com menos texto do que no C4. Um empate entre pontuações mantém a ordem de C3. A consulta é a afirmação bilingue (C4, C5) ou só a tradução inglesa (C4-en, C5-en). As variantes `-en` testam se misturar dois idiomas na mesma consulta prejudica o reranker; nas afirmações em inglês são iguais a C4 e C5.

## Avaliação

Cada idioma é avaliado com MRR@5, Recall@5 e nDCG@5. Como há um só artigo certo por afirmação, o nDCG@5 é `1/log2(1 + posição)` quando o artigo está nos 5 primeiros. A métrica oficial é a média simples do MRR@5 dos três idiomas: o alemão e o francês pesam tanto como o inglês, apesar de o inglês ter muito mais afirmações. Cada ranking guarda também a posição do artigo certo entre os 100 primeiros; o Recall@100 de C3 é o limite superior do que a reordenação pode alcançar.

Os modelos e as representações de C1–C5 foram escolhidos no dev, antes de qualquer avaliação no teste. Depois da correção dos erros descritos na secção de dados e nesta secção, todas as experiências foram corridas de novo, em dev e em teste, sem mudar essas escolhas. O teste serve só para relatar resultados.

## Análise estatística

No dev inglês há cerca de cinco afirmações por artigo, e essas afirmações não são independentes. Por isso a unidade de reamostragem é o artigo certo, dentro de cada idioma. Os intervalos de confiança a 95% são os percentis 2,5 e 97,5 de um bootstrap por grupos com 2 000 reamostragens. As comparações entre sistemas usam um teste de permutação emparelhado e bilateral, também por grupos: em cada uma de 10 000 permutações, o sinal da diferença de cada artigo é trocado ao acaso, e o valor-p é `(1 + n.º de permutações com |Δ| pelo menos igual ao observado)/(10 000 + 1)`. Tanto o intervalo como o teste usam a média oficial dos três idiomas. Os valores-p são corrigidos com o método de Holm dentro de cada família de comparações: o bloco A (10 comparações), os metadados (6), as menções, cada Bm contra o B correspondente (8), os metadados com as afirmações de C1 e C2 (6) e o bloco C (9). Duas das comparações do bloco C, C4-en contra C3 e C5 contra C4-en, foram acrescentadas depois de vistos os resultados de C4-en. A semente aleatória é 13.

## Ambiente

Tudo correu numa NVIDIA RTX 2060 com 6 GB, com PyTorch 2.14.1 (CUDA 13.0), transformers 5.26.0 e sentence-transformers 6.3.0. Codificar a coleção com BGE-M3 leva cerca de 14 minutos. A etapa mais demorada é a reordenação: o Qwen3-Reranker pontua cerca de 29 pares por segundo e o bge-reranker cerca de 73, o que dá perto de 5 horas para o dev e 8 horas para o teste com o Qwen3.
