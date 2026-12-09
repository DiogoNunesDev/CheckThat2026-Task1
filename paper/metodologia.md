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

## Avaliação

Cada idioma é avaliado com MRR@5, Recall@5 e nDCG@5. A métrica oficial é a média simples do MRR@5 dos três idiomas.

As afirmações sobre o mesmo artigo não são independentes. Os intervalos de confiança e os testes de comparação reamostram o artigo certo, dentro de cada idioma. As diferenças referidas no texto são significativas depois da correção de Holm, salvo quando se indica o contrário.
