# Resultados e discussão

Os números abaixo são do teste. A média é a média simples do MRR@5 dos três idiomas. O sistema final, o C5, foi escolhido no desenvolvimento entre as configurações planeadas, e aí tem 0,5932.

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
| Soma ponderada de BM25, BGE-M3 e Qwen3 (C9) | 0,6203 | 0,5674 | 0,6268 | 0,6048 |

O sistema final é a penúltima linha. No teste tem MRR@5 de 0,5766, com intervalo de confiança a 95% [0,557; 0,597]. O Recall@5 médio é 0,6870 e o nDCG@5 médio é 0,6042. Entre 37 equipas do leaderboard oficial, este resultado ficaria em 16.º, entre BoPC (0,5940) e Cobalt (0,5746). A posição é indicativa: a avaliação foi feita depois de as etiquetas do teste serem publicadas, e não houve submissão.

A última linha é o C9, uma variante feita depois dessa escolha, com os pesos fixados no desenvolvimento. É o melhor resultado medido no teste, 0,6048, e ficaria em 13.º. Está descrito em "Variantes seguintes", mais abaixo.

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

No teste, o C5 deixa o artigo certo fora dos cinco primeiros em 2 489 afirmações. Em 1 349 desses casos o artigo nem está entre os 100 candidatos da fusão. O limite passou a ser a primeira fase.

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

Subir o contexto de 512 para 1024 tokens, ainda só com título e resumo, acrescenta 0,0046. O Recall@5 médio passa de 0,6962 para 0,7035 e o nDCG@5 de 0,6191 para 0,6244. O ganho existe nos três idiomas, mas é pequeno e não é significativo (p ajustado 0,1811).

Pôr a revista e os nomes dos autores antes do resumo, a 1024 tokens, sobe o C7 em 0,0149 (p ajustado 0,0044) e o C5 em 0,0195 (p ajustado 0,0036). A média fica em 0,6127, com intervalo de confiança a 95% [0,587; 0,637]. O inglês sobe 0,0196, o alemão 0,0172 e o francês 0,0079. As afiliações não entram: o campo leva só o nome de cada autor. O Recall@5 médio é 0,7077 e o nDCG@5 médio é 0,6366.

A soma ponderada usa as pontuações do BM25, do BGE-M3 e do Qwen3-0.6B a 512 tokens, normalizadas por afirmação dentro dos 100 candidatos. Os pesos foram escolhidos neste mesmo split, numa grelha de 0,1: 0,1 para o BM25, 0,1 para o BGE-M3 e 0,8 para o Qwen3. A média fica em 0,6153, mais 0,0222 do que o C5 (p ajustado 0,0006), com o inglês em 0,6441, o alemão em 0,5232 e o francês em 0,6787. O Recall@5 médio é 0,7069 e o nDCG@5 médio é 0,6384. É o melhor dos três. O peso foi escolhido no mesmo conjunto em que este número de desenvolvimento é medido.

No teste, com esses pesos, o C9 tem MRR@5 de 0,6048, com intervalo de confiança a 95% [0,586; 0,625]: inglês 0,6203, alemão 0,5674, francês 0,6268. São mais 0,0283 do que o C5 no teste (0,5766), com p ajustado 0,0001. O Recall@5 médio é 0,7013 e o nDCG@5 médio é 0,6290. O ganho aparece nos três idiomas: +0,0282 em inglês, +0,0325 em alemão e +0,0241 em francês. Entre 37 equipas, 0,6048 ficaria em 13.º, entre varytrieval (0,6388) e FELLA (0,5961). A posição continua indicativa: não houve submissão.

O Qwen3-Reranker-4B lê os mesmos 100 candidatos, a 512 tokens, só com título e resumo. No desenvolvimento a média é 0,6585, com intervalo de confiança a 95% [0,635; 0,684], mais 0,0653 do que o C5 e mais 0,0431 do que o C9 (p ajustado 0,0006 nas duas comparações). O inglês sobe para 0,6692, o alemão para 0,5922 e o francês para 0,7140. O Recall@5 médio é 0,7445 e o nDCG@5 médio é 0,6801. É o melhor resultado neste split. O teste deste modelo não foi corrido.

Os valores-p desta secção são do teste de permutação usado em todo o trabalho, com a correção de Holm dentro da família das variantes (seis comparações no desenvolvimento e, no teste, só C9 contra C5).

## Estimativa no teste do C6, do C7 e do C8

Estes três sistemas não têm resultado no teste. Para os situar, estimámos esse resultado a partir do desenvolvimento, com o C5 como âncora, porque foi avaliado nos dois splits (`experiments/estimate_test.py`, resultados em `results/analysis/test/estimate.json`). Em cada idioma, as afirmações são agrupadas pela posição do artigo certo na ordenação do C5: 1.ª, 2.ª a 5.ª, 6.ª a 20.ª, 21.ª a 100.ª, ou fora dos 100 candidatos. O MRR@5 do sistema em cada grupo, medido no desenvolvimento, é ponderado pela proporção de afirmações desse grupo no teste. O método supõe que, para a mesma posição no C5, o sistema se comporta da mesma forma nos dois splits. O intervalo vem de 2 000 reamostragens dos artigos, nos dois splits.

| Sistema | Desenvolvimento | Teste estimado [IC 95%] | Posição estimada |
|---|---:|---|---|
| C6, Qwen3-Reranker-4B | 0,6585 | 0,6526 [0,6333; 0,6730] | 9.º (8.º a 13.º) |
| C8, C7 com revista e autores | 0,6127 | 0,6022 [0,5820; 0,6225] | 13.º (13.º a 16.º) |
| C7, Qwen3-0.6B a 1024 tokens | 0,5978 | 0,5844 [0,5655; 0,6036] | 16.º (13.º a 18.º) |

Para validar o método, aplicámo-lo a cinco sistemas com resultado conhecido no teste.

| Sistema | Desenvolvimento | Estimativa | Teste medido | Erro |
|---|---:|---:|---:|---:|
| C9 | 0,6153 | 0,6031 | 0,6048 | -0,0018 |
| C3 | 0,5050 | 0,4967 | 0,5003 | -0,0036 |
| C5-en | 0,5871 | 0,5746 | 0,5787 | -0,0041 |
| C4-en | 0,5410 | 0,5324 | 0,5460 | -0,0135 |
| C4 | 0,4137 | 0,4056 | 0,4265 | -0,0210 |

O erro foi sempre negativo, ou seja, a estimativa ficou sempre abaixo do valor medido. Nos dois sistemas que usam o Qwen3 (C9 e C5-en), não passou de -0,004. No C4-en e no C4, que usam o bge-reranker, o próprio valor de desenvolvimento ficou mais perto do teste do que a estimativa. O valor medido caiu dentro do intervalo em quatro dos cinco casos, e a exceção foi o C4. O C6 é um Qwen3-Reranker, como o C5, e está por isso mais perto dos casos em que o método acertou. O seu valor de desenvolvimento, sem correção, daria o mesmo 9.º lugar.

Estas posições são estimativas. Não substituem uma execução no teste e não devem aparecer misturadas com os resultados medidos.

# Conclusões

Os embeddings multilingues recuperam o que o BM25 perde quando a afirmação e o artigo partilham pouco vocabulário, e quando a afirmação não está em inglês. Traduzir a afirmação repõe a maior parte desse desempenho no BM25. Juntar as duas listas é melhor do que usar cada uma sozinha. A reordenação com o Qwen3-Reranker é o ganho seguinte, nos três idiomas.

Autores e revista ajudam pouco na primeira fase. Poucas afirmações os nomeiam, e o modelo denso muitas vezes não chega a lê-los. Postos antes do resumo, no reranker, já melhoram o desenvolvimento (C8).

Entre as configurações planeadas, o sistema escolhido no desenvolvimento é a fusão de BM25 traduzido com BGE-M3 bilingue, reordenada pelo Qwen3-Reranker (C5, 0,5766 no teste, 16.º). O melhor resultado medido no teste é o C9, a soma ponderada das três pontuações (0,6048, 13.º). O melhor no desenvolvimento é o C6, com o Qwen3-Reranker-4B (0,6585), e a estimativa para o teste é 0,653, perto do 9.º lugar.

# Limitações e trabalho futuro

Nenhum modelo foi afinado, e o split de treino não foi usado. A comparação com o leaderboard foi calculada depois da campanha.

O BGE-M3 e o reranker do C5 leem no máximo 512 tokens. Cerca de um quinto dos resumos é mais longo. Os metadados só foram testados na primeira fase e não entram no C5. A variante que os passa ao reranker, e a que alarga o contexto para 1024 tokens, estão medidas no desenvolvimento. A qualidade da tradução não foi medida. A consulta só em inglês para o bge-reranker foi desenhada depois de a consulta bilingue falhar no desenvolvimento. O teste confirma esse resultado, mas o número de desenvolvimento dessa variante é exploratório. Os pesos do C9 foram escolhidos no desenvolvimento, por isso o seu número nesse split é otimista.

O C9 já foi medido no teste. O C6, o C7 e o C8 só têm uma estimativa para esse split, validada em cinco sistemas. Falta corrê-los no teste, afinar um modelo denso com o split de treino, e acrescentar uma etapa de verificação com um modelo de linguagem que escolha a fonte entre os candidatos já reordenados.
