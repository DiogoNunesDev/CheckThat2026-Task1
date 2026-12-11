# Resultados e discussão

Os números abaixo são do teste. A média é a média simples do MRR@5 dos três idiomas. O sistema foi escolhido no desenvolvimento, onde o mesmo sistema final tem 0,5932.

| Sistema | EN | DE | FR | Média |
|---|---:|---:|---:|---:|
| BM25, afirmação original | 0,5086 | 0,1471 | 0,2050 | 0,2869 |
| BM25, afirmação traduzida | 0,5086 | 0,3529 | 0,4701 | 0,4439 |
| BGE-M3, afirmação original | 0,4902 | 0,4092 | 0,4772 | 0,4589 |
| BGE-M3, original e tradução | 0,4902 | 0,4258 | 0,4904 | 0,4688 |
| Fusão dos dois | 0,5448 | 0,4388 | 0,5173 | 0,5003 |
| Fusão + bge-reranker, consulta bilingue | 0,5575 | 0,3265 | 0,3956 | 0,4265 |
| Fusão + bge-reranker, consulta em inglês | 0,5575 | 0,5024 | 0,5780 | 0,5460 |
| Fusão + Qwen3-Reranker | 0,5921 | 0,5349 | 0,6027 | 0,5766 |

O sistema final é a última linha. No teste tem MRR@5 de 0,5766, com intervalo de confiança a 95% [0,557; 0,597]. O Recall@5 médio é 0,6870 e o nDCG@5 médio é 0,6042. Entre 37 equipas do leaderboard oficial, este resultado ficaria em 16.º, entre BoPC (0,5940) e Cobalt (0,5746). A posição é indicativa: a avaliação foi feita depois de as etiquetas do teste serem publicadas, e não houve submissão.

## Sobreposição lexical

O BM25 sobre o texto original funciona em inglês e falha em alemão e francês, porque os artigos estão em inglês. Traduzir as afirmações sobe a média de 0,2869 para 0,4439. O ganho está no alemão e no francês. Em inglês o texto não muda.

O BGE-M3 sobre as afirmações originais chega a 0,4589, mais 0,1720 do que o BM25 original. Juntar a tradução à afirmação original sobe para 0,4688. Os embeddings multilingues já aproximam alemão e francês do inglês. A tradução continua a ser o que torna o BM25 utilizável nesses dois idiomas.

A sobreposição lexical explica a diferença. Em inglês, no quartil em que a afirmação partilha menos palavras com o artigo certo, o MRR@5 do BM25 é cerca de 0,04. No quartil de maior sobreposição é cerca de 0,93. O BGE-M3 varia menos entre os dois extremos. O Qwen3-Reranker ganha sobretudo onde a sobreposição é baixa: cerca de 0,23 no quartil mais baixo, em inglês.

Em inglês, com muita sobreposição, o BM25 chega a ser o melhor dos dois. A vantagem do modelo denso vem do alemão, do francês e das afirmações que não repetem o vocabulário do artigo.

## Metadados

Acrescentar autores ou revista muda a média em cerca de 0,02, no máximo. No teste, os autores baixam o BM25 em 0,0201 e sobem o BGE-M3 em 0,0097. A revista sobe o BM25 em 0,0050. Manter as `@menções` como palavras muda o BM25 em menos de 0,005.

São poucas as afirmações que dão essa pista. No teste, 703 de 8 172 (8,6%) nomeiam a revista do artigo certo e 689 (8,4%) nomeiam um autor ou uma instituição. O ganho aparece sobretudo nessas afirmações. Nas outras, o campo extra quase não altera o resultado. No desenvolvimento, a direção é a mesma e nenhum efeito no BGE-M3 é significativo. Por isso o sistema final fica com título e resumo.

Parte do efeito pequeno no BGE-M3 vem da truncagem. Cerca de 20% dos artigos já enchem os 512 tokens com o título e o resumo, por isso o modelo não chega a ler os autores.

## Fusão e reordenação

A fusão é melhor do que cada uma das suas entradas: mais 0,0564 do que o BM25 traduzido e mais 0,0315 do que o BGE-M3 bilingue. Os dois acertam em afirmações diferentes. Juntar as listas também aumenta o número de artigos certos entre os 100 candidatos. No teste, o Recall@100 da fusão é 0,832. Esse valor é o teto de qualquer reranker.

O Qwen3-Reranker acrescenta 0,0763 à fusão e melhora os três idiomas. O bge-reranker com a consulta bilingue perde 0,0738. A perda está no alemão e no francês. Com a consulta só em inglês, o mesmo reranker ganha 0,0457 sobre a fusão. O que o prejudicava era misturar dois idiomas na mesma consulta. No Qwen3, trocar a consulta bilingue pela tradução inglesa muda a média em 0,0021 (p = 0,5603).

No teste, o sistema final deixa o artigo certo fora dos cinco primeiros em 2 489 afirmações. Em 1 349 desses casos o artigo nem está entre os 100 candidatos da fusão. O limite passou a ser a primeira fase.

A ordem dos sistemas principais é a mesma no desenvolvimento e no teste. A única troca é entre as duas consultas do Qwen3, e essa diferença não é significativa em nenhum dos splits.

## Variantes seguintes, no desenvolvimento

A tabela é do desenvolvimento, com 4 993 afirmações. A referência é o C5, a fusão reordenada pelo Qwen3-Reranker-0.6B a 512 tokens, com MRR@5 de 0,5932. O C6, o C7 e o C8 não foram corridos no teste: o de 4B levaria cerca de 17 horas e meia, e cada um dos de 1024 tokens cerca de 6 horas. O C9 foi, com os pesos fixados aqui.

| Sistema | EN | DE | FR | Média |
|---|---:|---:|---:|---:|
| C5, Qwen3-0.6B, 512 tokens | 0,6165 | 0,5051 | 0,6579 | 0,5932 |
| C7, o mesmo modelo, 1024 tokens | 0,6248 | 0,5088 | 0,6597 | 0,5978 |
| C8, C7 com revista e autores no início | 0,6445 | 0,5260 | 0,6676 | 0,6127 |
| C9, soma ponderada de BM25, BGE-M3 e Qwen3 | 0,6441 | 0,5232 | 0,6787 | 0,6153 |
| C6, Qwen3-Reranker-4B, 512 tokens | 0,6692 | 0,5922 | 0,7140 | 0,6585 |

Subir o contexto de 512 para 1024 tokens, ainda só com título e resumo, acrescenta 0,0046. O Recall@5 médio passa de 0,6962 para 0,7035 e o nDCG@5 de 0,6191 para 0,6244. O ganho existe nos três idiomas e é pequeno.

Pôr a revista e os nomes dos autores antes do resumo, a 1024 tokens, sobe o C7 em 0,0149 e o C5 em 0,0195. A média fica em 0,6127. O inglês sobe 0,0196, o alemão 0,0172 e o francês 0,0079. As afiliações não entram: o campo leva só o nome de cada autor. O Recall@5 médio é 0,7077 e o nDCG@5 médio é 0,6366.

A soma ponderada usa as pontuações do BM25, do BGE-M3 e do Qwen3-0.6B a 512 tokens, normalizadas por afirmação dentro dos 100 candidatos. Os pesos foram escolhidos neste mesmo split, numa grelha de 0,1: 0,1 para o BM25, 0,1 para o BGE-M3 e 0,8 para o Qwen3. A média fica em 0,6153, mais 0,0222 do que o C5, com o inglês em 0,6441, o alemão em 0,5232 e o francês em 0,6787. O Recall@5 médio é 0,7069 e o nDCG@5 médio é 0,6384. É o melhor dos três. O peso foi escolhido no mesmo conjunto em que este número de desenvolvimento é medido.

No teste, com esses pesos, o C9 tem MRR@5 de 0,6048: inglês 0,6203, alemão 0,5674, francês 0,6268. São mais 0,0283 do que o C5 no teste (0,5766). O Recall@5 médio é 0,7013 e o nDCG@5 médio é 0,6290. O ganho aparece nos três idiomas: +0,0282 em inglês, +0,0325 em alemão e +0,0241 em francês. Entre 37 equipas, 0,6048 ficaria em 13.º, entre varytrieval (0,6388) e FELLA (0,5961). A posição continua indicativa: não houve submissão.

O Qwen3-Reranker-4B lê os mesmos 100 candidatos, a 512 tokens, só com título e resumo. No desenvolvimento a média é 0,6585, mais 0,0653 do que o C5 e mais 0,0431 do que o C9. O inglês sobe para 0,6692, o alemão para 0,5922 e o francês para 0,7140. O Recall@5 médio é 0,7445 e o nDCG@5 médio é 0,6801. É o melhor resultado neste split. O teste deste modelo não foi corrido.

# Conclusões

Os embeddings multilingues recuperam o que o BM25 perde quando a afirmação e o artigo partilham pouco vocabulário, e quando a afirmação não está em inglês. Traduzir a afirmação repõe a maior parte desse desempenho no BM25. Juntar as duas listas é melhor do que usar cada uma sozinha. A reordenação com o Qwen3-Reranker é o ganho seguinte, nos três idiomas.

Autores e revista ajudam pouco. Poucas afirmações os nomeiam, e o modelo denso muitas vezes não chega a lê-los. O sistema escolhido no desenvolvimento, e confirmado no teste, é a fusão de BM25 traduzido com BGE-M3 bilingue, reordenada pelo Qwen3-Reranker.

# Limitações e trabalho futuro

Nenhum modelo foi afinado, e o split de treino não foi usado. A comparação com o leaderboard foi calculada depois da campanha.

O BGE-M3 e o sistema final leem no máximo 512 tokens. Cerca de um quinto dos resumos é mais longo. No sistema final, os metadados só entram na primeira fase. A variante que os passa ao reranker, e a que alarga o contexto para 1024 tokens, estão medidas no desenvolvimento. A qualidade da tradução não foi medida. A consulta só em inglês para o bge-reranker foi desenhada depois de a consulta bilingue falhar no desenvolvimento. O teste confirma esse resultado, mas o número de desenvolvimento dessa variante é exploratório.

O C9 já foi medido no teste. Falta repetir o C6, o C7 e o C8 nesse split, afinar um modelo denso com o split de treino, e acrescentar uma etapa de verificação com um modelo de linguagem que escolha a fonte entre os candidatos já reordenados.
