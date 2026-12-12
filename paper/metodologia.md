# Metodologia

O trabalho compara recuperação lexical e semântica na mesma coleção e nas mesmas afirmações, e responde a três perguntas.

1. Em que medida os embeddings recuperam o que o BM25 perde quando a afirmação partilha poucas palavras com o artigo.
2. O que muda ao acrescentar autores e revista ao título e ao resumo.
3. O que a fusão dos dois sinais e uma segunda etapa de reordenação acrescentam ao topo dos resultados.

Nenhum modelo foi treinado neste projeto. Os modelos usados já vinham treinados e foram aplicados tal como estão. As escolhas do sistema final foram feitas no desenvolvimento. O teste serviu só para reportar resultados.

## Recuperação lexical

O BM25 foi implementado de raiz, com k1 = 1,5, b = 0,75 e o IDF do Lucene. O texto passa a minúsculas e é partido em palavras. Saem as palavras de um carácter e uma lista curta de stopwords do idioma da consulta. Não há stemming. Cada palavra da consulta conta uma vez. O artigo de base é o título seguido do resumo.

## Recuperação semântica

Comparámos três modelos multilingues: multilingual-E5-base, multilingual-E5-large e BGE-M3, este só com o vetor denso. Os modelos E5 usam os prefixos `query:` e `passage:`. Afirmações e artigos são truncados a 512 tokens. A pesquisa é a semelhança do cosseno sobre os 10 000 artigos.

## Tradução

As afirmações alemãs e francesas foram traduzidas para inglês com MarianMT. Há três textos de consulta: o original, a tradução e os dois seguidos. As afirmações inglesas não mudam.

## Metadados

Sobre o título e o resumo, acrescentámos os autores, a revista, ou os dois. Cada variante foi corrida com BM25 e com BGE-M3. O campo dos autores inclui as afiliações. Os campos são juntados por espaços, sem rótulos.

Repetimos estas variantes com as `@menções` mantidas como palavras, e também com as consultas que o sistema final usa: afirmação traduzida no BM25 e afirmação original seguida da tradução no BGE-M3.

O BM25 lê o texto inteiro. O BGE-M3 fica pelos 512 tokens, por isso autores e revista, escritos no fim, ficam de fora nos artigos longos.

## Fusão e reordenação

O sistema final tem duas fases. Na primeira, o BM25 e o BGE-M3 devolvem 100 artigos cada um. O BM25 usa a afirmação traduzida. O BGE-M3 usa a afirmação original seguida da tradução. Os dois leem título e resumo. As listas são fundidas com Reciprocal Rank Fusion (k = 60).

Na segunda fase, um reranker reordena esses 100 candidatos, também sobre título e resumo. Comparámos dois modelos. O bge-reranker-v2-m3 é um cross-encoder. O Qwen3-Reranker-0.6B é um modelo de linguagem usado como classificador de sim ou não. A consulta do reranker é bilingue, ou só a tradução inglesa.

Cada par de consulta e artigo tem no máximo 512 tokens. Uma consulta com mais de 256 tokens é cortada, e quando o par não cabe perde-se o fim do artigo. O bge-reranker pontua o par com o logit do classificador. O Qwen3 recebe a instrução "Given a social-media claim, retrieve the scientific paper it refers to.", e a pontuação é log P(yes) - log P(no), calculada em float32. Em float16, muitos artigos ficavam empatados com P(yes) arredondado a 1. Um empate mantém a ordem da fusão.

## Variantes

Depois de escolhido o C5, testámos quatro variantes da segunda fase, todas sobre os mesmos 100 candidatos e com a consulta bilingue. O C7 usa o Qwen3-Reranker-0.6B com 1024 tokens em vez de 512. O C8 é o C7 com a revista e os nomes dos autores, sem afiliações, entre o título e o resumo, cada campo com o seu rótulo. Assim o corte no fim do texto já não os apaga. O C6 usa o Qwen3-Reranker-4B, a 512 tokens.

O C9 é uma soma ponderada das pontuações do BM25 (afirmação traduzida), do BGE-M3 (original e tradução) e do Qwen3-Reranker-0.6B. Cada pontuação é normalizada por min-max dentro dos 100 candidatos da afirmação. Os pesos somam 1 e foram escolhidos no desenvolvimento, numa grelha de 0,1 com 66 combinações. Ficaram 0,1 para o BM25, 0,1 para o BGE-M3 e 0,8 para o Qwen3, e o teste usa esses pesos sem os mudar.

Só o C9 foi corrido no teste. O C6 levaria cerca de 17 horas e meia nesse split, e o C7 e o C8 cerca de 6 horas cada.

## Avaliação

Cada idioma é avaliado com MRR@5, Recall@5 e nDCG@5. A métrica oficial é a média simples do MRR@5 dos três idiomas.

As afirmações sobre o mesmo artigo não são independentes. Os intervalos de confiança e os testes de comparação reamostram o artigo certo, dentro de cada idioma. Os intervalos de confiança a 95% vêm de 2 000 reamostragens. As comparações usam um teste de permutação emparelhado com 10 000 permutações, em que o sinal da diferença de cada artigo é trocado ao acaso. O menor valor-p possível é, por isso, cerca de 0,0001. A semente é 13. A correção de Holm é feita dentro de cada família de comparações: PI1, três famílias da PI2 (metadados, `@menções` mantidas e consultas do bloco C), PI3 e variantes. As diferenças referidas no texto são significativas depois dessa correção, salvo quando se indica o contrário.

## Estimativa no teste

O C6, o C7 e o C8 não foram corridos no teste. Para os situar, o resultado no teste é estimado a partir do desenvolvimento, com o C5 como âncora. Em cada idioma, as afirmações são agrupadas pela posição do artigo certo no C5 (1.ª, 2.ª a 5.ª, 6.ª a 20.ª, 21.ª a 100.ª, fora dos candidatos). O MRR@5 do sistema em cada grupo, no desenvolvimento, é ponderado pela proporção desse grupo no teste. O intervalo vem de 2 000 reamostragens dos artigos nos dois splits. O método foi validado em cinco sistemas com teste conhecido (C3, C4, C4-en, C5-en e C9). O código está em `experiments/estimate_test.py`.
