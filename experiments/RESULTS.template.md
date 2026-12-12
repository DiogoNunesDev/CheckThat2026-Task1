# CheckThat! 2026, tarefa 1: resultados e comparações

Resultados de todas as experiências, no dev e no teste. Para os números principais chega a secção 1, e o resto do ficheiro tem os pormenores, os testes de significância e as tabelas completas.

O RESULTS.md não se edita à mão. O `experiments/build_results_md.py` pega no texto de `experiments/RESULTS.template.md` e preenche as tabelas e os números a partir de `results/analysis/<split>/analysis.json`, `results/analysis/test/estimate.json` e `results/metrics/`. Quando um resultado muda, basta voltar a correr o script. Nada aqui cita afirmações ou resumos, porque o dataset não pode ser partilhado.

## Índice

1. Resultados principais
2. Tarefa, dados e avaliação
3. Sistemas e experiências
4. Resultados no teste e no dev
5. Testes de significância
6. PI1: recuperação lexical vs. densa, e sobreposição lexical
7. PI2: metadados e @menções
8. PI3: fusão e reordenação
9. Posição no leaderboard
10. Variantes C6-C9
11. Figuras
12. Ressalvas e limitações

Apêndices:
- A: intervalos de confiança por idioma
- B: Recall@5 e nDCG@5 por idioma
- C: Recall@k por idioma
- D: matrizes de transição
- E: afirmações com e sem uma pista de metadados

---

## 1. Resultados principais

O sistema final é o C5. O BM25 pesquisa com a afirmação traduzida para inglês e o BGE-M3 com a afirmação original seguida da tradução. O RRF funde os 100 primeiros de cada um e o Qwen3-Reranker-0.6B reordena esses 100 candidatos. Escolhemos o C5 no dev, entre as configurações que tínhamos planeado, porque teve o melhor resultado de C1-C5 ({{mean:dev:C5}}).

No teste, o C5 tem {{mean:test:C5}} de MRR@5 oficial, com intervalo de confiança a 95% {{ci:test:C5}} (EN {{mrr:test:C5:en}}, DE {{mrr:test:C5:de}}, FR {{mrr:test:C5:fr}}). Ficaria na {{rank:C5}}.ª posição de 37 equipas, entre BoPC e Cobalt, numa comparação que é só indicativa (secção 9).

Das variantes que corremos depois do C5 (secção 10), duas contam para este resumo. O C9 soma as pontuações do BM25, do BGE-M3 e do Qwen3 com pesos escolhidos no dev, e é o melhor resultado medido no teste, com {{mean:test:C9}} (intervalo a 95% {{ci:test:C9}}). A diferença para o C5 é {{d:test:Variantes:C9:C5}}, com p = {{ph:test:Variantes:C9:C5}} depois da correção de Holm, e ficaria na {{rank:C9}}.ª posição. O C6 troca o reranker pelo Qwen3-Reranker-4B. É o melhor no dev, com {{mean:dev:C6}} ({{d:dev:Variantes:C6:C5}} sobre o C5), mas não foi corrido no teste. Com o método da secção 10.2, a estimativa para o teste é {{est:C6:mean}} {{est:C6:ci}}, o que daria a {{est:C6:point}}.ª posição ({{est:C6:best}}.ª a {{est:C6:worst}}.ª).

De onde vem o resultado, com os números do teste na média oficial. Todas as diferenças são significativas depois da correção de Holm, menos aquelas em que se indica o p.
- Sobre as afirmações originais, o BGE-M3 ganha {{d:test:PI1:A4:A1}} ao BM25. Traduzir as afirmações recupera a maior parte do que o BM25 perde em alemão e francês ({{d:test:PI1:A5:A1}}).
- A fusão do BM25 com o BGE-M3 é melhor do que cada um deles, por {{d:test:PI3:C3:C1}} face ao BM25 e {{d:test:PI3:C3:C2}} face ao BGE-M3.
- Reordenar com o Qwen3 acrescenta {{d:test:PI3:C5:C3}} à fusão.
- Com a consulta bilingue, o bge-reranker-v2-m3 fica abaixo da fusão sem reordenação (C4 - C3 = {{d:test:PI3:C4:C3}}), e a perda está toda no alemão e no francês. Com uma consulta só em inglês passa a ganhar {{d:test:PI3:C4-en:C3}}. O que o prejudicava era misturar dois idiomas na mesma consulta.
- No Qwen3, o idioma da consulta não muda nada de significativo (C5-en - C5 = {{d:test:PI3:C5-en:C5}}, p = {{p:test:PI3:C5-en:C5}}).
- Os metadados mudam os resultados em cerca de 0,02, no máximo. Os autores prejudicam o BM25 ({{d:test:PI2:B2:B1}}) e ajudam um pouco o BGE-M3 ({{d:test:PI2:B2-bge:B1-bge}}), e a revista ajuda um pouco o BM25 ({{d:test:PI2:B3:B1}}). Só {{cue:test:venue}} afirmações do teste mencionam a revista do artigo certo, e {{cue:test:authors}} mencionam um dos seus autores ou uma das suas instituições.

## 2. Tarefa, dados e avaliação

Cada afirmação de uma rede social está em inglês, alemão ou francês. O sistema tem de encontrar o único artigo científico a que a afirmação se refere, numa coleção comum de 10 000 artigos em inglês. Cada artigo tem título, resumo, autores com afiliações e revista.

Afirmações avaliadas:

{{table:data}}

Segundo [paper/dados_e_preprocessamento.md](paper/dados_e_preprocessamento.md):
- O split train (14 977 afirmações EN, 1 460 DE e 2 807 FR) não foi usado: todos os sistemas aqui são zero-shot.
- Dentro de cada idioma, train, dev e teste não partilham artigos.
- Em inglês há cerca de cinco afirmações por artigo, e em alemão e francês perto de uma.
- As afirmações do dev apontam para 800 (EN), 300 (DE) e 500 (FR) artigos distintos, e as do teste para 1 074, 645 e 826.

Métricas:
- MRR@5 por idioma. Como a pontuação oficial é a média simples dos três idiomas, o alemão e o francês contam tanto como o inglês, embora o inglês tenha 78% das afirmações do dev e 74% das do teste.
- Também se apresentam o Recall@5 e o nDCG@5. Com um só artigo certo, nDCG@5 = 1/log2(1 + posição) quando o artigo está no top 5.
- Cada ranking guarda também a posição do artigo certo entre os 100 primeiros (`rank_100`). Isso dá o recall da primeira fase e o teto que a reordenação não pode ultrapassar.

Estatística. O método está descrito em [paper/metodologia.md](paper/metodologia.md), e aqui fica só o essencial. Como as afirmações sobre o mesmo artigo não são independentes, a unidade de reamostragem é o artigo certo, dentro de cada idioma. Os intervalos a 95% são os percentis de um bootstrap por grupos com 2 000 reamostragens. Para comparar sistemas usamos um teste de permutação emparelhado e bilateral, também por grupos, com 10 000 trocas de sinal, em que p = (1 + n.º de trocas com |Δ| pelo menos igual ao |Δ| observado) / 10 001. O p mínimo fica assim em cerca de 0,0001. Tanto os intervalos como os testes usam a média oficial.

Os valores-p são corrigidos com o método de Holm dentro de cada família: PI1 (10 comparações), PI2 (6), PI2 @ (8), PI2 MT (6), PI3 (9) e Variantes (6 no dev e só 1 no teste, porque só o C9 foi lá corrido). A semente aleatória é 13.

Tudo o que define C1-C5 (os modelos e as representações da afirmação e do artigo) foi escolhido no dev, tal como os pesos do C9. O teste serviu só para relatar resultados.

## 3. Sistemas e experiências

O sistema tem duas fases. Primeiro, o BM25 e um modelo denso devolvem 100 artigos cada um, e o Reciprocal Rank Fusion (RRF) junta as duas listas. Depois, um reranker reordena os 100 candidatos fundidos. Os blocos A e B estudam a primeira fase, e o bloco C estuda a fusão e a reordenação.

Componentes:
- BM25, implementado de raiz:
  - k1 = 1,5 e b = 0,75, com o IDF do Lucene, log(1 + (N - df + 0,5)/(df + 0,5)).
  - O texto passa a minúsculas e é partido em sequências de letras e dígitos. Saem as palavras de um carácter e uma lista curta de stopwords: a do inglês nos artigos e a do idioma da afirmação nas afirmações (a do inglês depois da tradução). Não há stemming.
  - Cada palavra da consulta conta uma vez. Em caso de empate, fica à frente o `pubkey` mais pequeno.
  - O top 5 é completado com artigos sem pontuação, para o avaliador oficial receber sempre cinco respostas. Esses artigos nunca entram na fusão.
- Recuperação densa:
  - `intfloat/multilingual-e5-base` e `intfloat/multilingual-e5-large`, com os seus prefixos `query:`/`passage:`, e `BAAI/bge-m3` (só o vetor denso).
  - As entradas são truncadas a 512 tokens e os vetores são normalizados.
  - A pesquisa é exata, sobre os 10 000 artigos, e os empates são resolvidos pelo `pubkey` mais pequeno.
- Tradução: MarianMT (`Helsinki-NLP/opus-mt-de-en`, `opus-mt-fr-en`), beam search com largura 4, no máximo 256 tokens na entrada e na saída.
  - Há três representações da afirmação: a original, a tradução e a bilingue (a original seguida da tradução).
  - As afirmações inglesas nunca mudam.
- Representações do artigo (bloco B): título + resumo (B1), mais os autores (B2), mais a revista (B3) ou mais os dois (B4). Os campos são concatenados por esta ordem, com espaços e sem rótulos. O campo dos autores inclui as afiliações.
- @menções: a limpeza tira as @menções. B1m-B4m mantêm-nas como palavras: `@TheLancet` fica "The Lancet" e `@Karl_Lauterbach` fica "Karl Lauterbach". A menção anonimizada `@user` sai sempre.
- Fusão (C3): RRF com k = 60 sobre os 100 primeiros de cada lista.
  - Os empates são frequentes: um artigo em 1.º lugar numa só das listas vale 1/61, seja qual for a lista.
  - Num empate, prevalece a melhor posição no modelo denso, depois a melhor posição no BM25 e, por fim, o `pubkey` mais pequeno.
- Reordenação: os rerankers reordenam os 100 candidatos de C3, lendo título + resumo.
  - A entrada é truncada a 512 tokens: a afirmação fica com 256, no máximo, e o artigo com o resto.
  - Os empates mantêm a ordem de C3.
  - O C4 usa o `BAAI/bge-reranker-v2-m3`, um cross-encoder multilingue, em meia precisão (fp16). A pontuação é o logit do par.
  - O C5 usa o `Qwen/Qwen3-Reranker-0.6B`, um modelo de linguagem usado como classificador sim/não.
    - O modelo corre em meia precisão (fp16), com o seu chat template e um bloco `<think>` vazio.
    - A instrução é "Given a social-media claim, retrieve the scientific paper it refers to."; a instrução e o chat template ocupam 73 dos 512 tokens.
    - A pontuação é log P(yes) - log P(no), calculada em precisão simples (float32).
  - C4 e C5 usam como consulta a afirmação bilingue (nas afirmações inglesas, a própria afirmação). C4-en e C5-en usam só a tradução inglesa. Como as afirmações inglesas não têm tradução, essas linhas são iguais às de C4 e C5 e são reutilizadas.

Experiências:

| ID | Sistema | Texto da afirmação | Texto do artigo |
|---|---|---|---|
| A1 | BM25 | original | título + resumo |
| A2 | multilingual-E5-base | original | título + resumo |
| A3 | multilingual-E5-large | original | título + resumo |
| A4 | BGE-M3 | original | título + resumo |
| A5 | BM25 | tradução inglesa | título + resumo |
| A6 | BGE-M3 | tradução inglesa | título + resumo |
| A7 | BGE-M3 | original + tradução | título + resumo |
| B1, B1-bge | BM25, BGE-M3 (iguais a A1 e A4) | original | título + resumo |
| B2, B2-bge | BM25, BGE-M3 | original | + autores |
| B3, B3-bge | BM25, BGE-M3 | original | + revista |
| B4, B4-bge | BM25, BGE-M3 | original | + autores + revista |
| B1m-B4m (e -bge) | como B1-B4 | original, com as @menções mantidas como palavras | como B1-B4 |
| B2t-B4t (e -bge) | como B2-B4 | como C1 no BM25, como C2 no BGE-M3 | como B2-B4 |
| C1 | BM25 (igual a A5, o melhor BM25) | tradução inglesa | título + resumo |
| C2 | BGE-M3 (igual a A7, o melhor modelo denso) | original + tradução | título + resumo |
| C3 | RRF de C1 e C2, 100 primeiros de cada | como C1 e C2 | título + resumo |
| C4 | C3 reordenado pelo bge-reranker-v2-m3 | consulta bilingue | título + resumo |
| C4-en | C3 reordenado pelo bge-reranker-v2-m3 | consulta em inglês | título + resumo |
| C5 | C3 reordenado pelo Qwen3-Reranker-0.6B | consulta bilingue | título + resumo |
| C5-en | C3 reordenado pelo Qwen3-Reranker-0.6B | consulta em inglês | título + resumo |
| C6 | C3 reordenado pelo Qwen3-Reranker-4B, 512 tokens | consulta bilingue | título + resumo |
| C7 | C3 reordenado pelo Qwen3-Reranker-0.6B, 1024 tokens | consulta bilingue | título + resumo |
| C8 | como C7 | consulta bilingue | título, revista, nomes dos autores e resumo, com rótulos |
| C9 | soma ponderada das pontuações de C1, C2 e C5 | como C1, C2 e C5 | título + resumo |

C6-C9 foram corridas depois de analisados C1-C5 e estão descritas na secção 10. B1t não foi corrida, porque seria igual a C1 e C2. Cada experiência grava `results/metrics/<ID>.json` e `results/rankings/<ID>.jsonl` no dev, e os mesmos ficheiros em `test/` no teste.

Os blocos A e B e as experiências C1-C5 correram num PC com uma NVIDIA RTX 2060 de 6 GB, em Windows 11, com Python 3.13, PyTorch 2.14.1 (CUDA 13.0), transformers 5.26.0 e sentence-transformers 6.3.0. Essa execução, nos dois splits (`experiments/run_all.ps1`), levou cerca de 24 horas, quase todas gastas a reordenar. O Qwen3-Reranker-0.6B fazia entre 27 e 31 pares afirmação-artigo por segundo e o bge-reranker entre 71 e 76.

## 4. Resultados no teste e no dev

MRR@5 oficial por idioma, a média oficial com o seu intervalo a 95%, e o Recall@5 e o nDCG@5 em média dos três idiomas. Os apêndices A e B dão os intervalos, o Recall@5 e o nDCG@5 de cada idioma.

### 4.1 Teste

{{table:results_test}}

### 4.2 Dev

{{table:results_dev}}

### 4.3 Dev vs. teste

{{table:dev_vs_test}}

Na tabela, o C6, o C7 e o C8 ficam com - no teste, porque só foram avaliados no dev (a secção 10.2 tem uma estimativa). Todos os sistemas da primeira fase descem um pouco do dev para o teste, entre 0,001 e 0,018. A ordem dos sistemas principais, essa, é a mesma nos dois splits, A1 < C4 < C1 < C2 < C3 < C4-en < C5 e C5-en, e a única troca é entre o C5 e o C5-en, cuja diferença não é significativa em nenhum dos splits.

A reordenação muda o resultado um pouco menos no teste do que no dev. C5 - C3 é {{dm:test:C5:C3}} no teste e {{dm:dev:C5:C3}} no dev, e a perda do C4 face ao C3 é {{dm:test:C4:C3}} no teste e {{dm:dev:C4:C3}} no dev.

## 5. Testes de significância

Δ é o primeiro sistema menos o segundo, na média oficial. O p é bilateral, e o p (Holm) é corrigido dentro da família. Os p (Holm) abaixo de 0,05 estão a negrito. Com 10 000 permutações o menor p é 0,0001, e o método de Holm multiplica-o pelo tamanho da família. É por isso que aparecem tantos valores entre 0,0006 e 0,0010.

### 5.1 PI1: modelos e representações da afirmação (10 comparações)

{{table:sig_PI1}}

### 5.2 PI2: campos de metadados, afirmações originais (6 comparações)

{{table:sig_PI2}}

### 5.3 PI2: @menções mantidas como palavras (8 comparações)

{{table:sig_PI2_at}}

### 5.4 PI2: campos de metadados com as afirmações de C1 e C2 (6 comparações)

{{table:sig_PI2_MT}}

### 5.5 PI3: fusão e reordenação (9 comparações)

{{table:sig_PI3}}

As duas últimas linhas, C4-en vs. C3 e C5 vs. C4-en, foram acrescentadas depois de vistos os resultados de C4-en, como diz o [paper/metodologia.md](paper/metodologia.md).

### 5.6 Variantes C6-C9 (6 comparações no dev, 1 no teste)

{{table:sig_Variantes}}

Como só o C9 foi corrido no teste, a família do teste tem uma só comparação e as outras linhas ficam com -.

## 6. PI1: recuperação lexical vs. densa, e sobreposição lexical

### 6.1 Bloco A

O BM25 sobre as afirmações originais (A1) só funciona em inglês, porque os artigos estão em inglês. No teste tem EN {{mrr:test:A1:en}}, DE {{mrr:test:A1:de}} e FR {{mrr:test:A1:fr}}. Com as afirmações traduzidas (A5), o BM25 sobe para {{mrr:test:A5:de}} em alemão e {{mrr:test:A5:fr}} em francês, um ganho de {{d:test:PI1:A5:A1}} na média oficial.

Os modelos densos multilingues não precisam da tradução. O BGE-M3 sobre as afirmações originais (A4) já chega a {{mean:test:A4}}. Juntar a tradução à afirmação (A7) acrescenta {{d:test:PI1:A7:A4}}, significativo nos dois splits, e usar só a tradução (A6) acrescenta {{d:test:PI1:A6:A4}}, que só é significativo no teste. Entre A7 e A6 não há diferença significativa, nem no dev nem no teste. Quanto ao tamanho do modelo, o mE5-large é melhor do que o mE5-base ({{d:test:PI1:A3:A2}}), mas entre o BGE-M3 e o mE5-large a diferença não é significativa em nenhum dos splits ({{d:dev:PI1:A4:A3}} no dev, {{d:test:PI1:A4:A3}} no teste).

O inglês é a exceção. Aí, o BM25 é tão bom como o BGE-M3, ou melhor (teste: {{mrr:test:A1:en}} vs. {{mrr:test:A4:en}}; dev: {{mrr:dev:A1:en}} vs. {{mrr:dev:A4:en}}). A vantagem do modelo denso vem toda do alemão e do francês.

### 6.2 MRR@5 por sobreposição lexical

A sobreposição lexical é a fração das palavras de conteúdo da afirmação, em inglês, que também aparecem no título + resumo do artigo certo. As palavras de conteúdo vêm do tokenizador do BM25, sem stopwords. Nas afirmações alemãs e francesas, o texto inglês é a tradução do MarianMT.

As afirmações de cada idioma são divididas em quartis de sobreposição, e uma afirmação no limite entre dois quartis fica no de baixo. O ρ de Spearman é a correlação entre a sobreposição de uma afirmação e o seu reciprocal rank (RR: o inverso da posição do artigo certo, se estiver no top 5, e 0 se não estiver).

As linhas A1 do alemão e do francês usam a afirmação original, mas a sobreposição é medida na tradução, de modo que essas linhas não seguem os quartis.

{{table:overlap_test}}

{{table:overlap_dev}}

Em inglês, no teste, o BM25 depende muito mais da sobreposição do que o BGE-M3. Vai de {{q:test:A1:en:1}} no quartil mais baixo a {{q:test:A1:en:4}} no mais alto (ρ = {{rho:test:A1:en}}), enquanto o BGE-M3 vai de {{q:test:A4:en:1}} a {{q:test:A4:en:4}} (ρ = {{rho:test:A4:en}}). Quando a sobreposição é baixa ganha a recuperação densa, e quando é alta ganha o BM25.

O Qwen3 (C5) ganha sobretudo onde a sobreposição é baixa, com {{q:test:C5:en:1}} no quartil mais baixo contra {{q:test:C3:en:1}} do C3. No quartil mais alto fica abaixo do C3 ({{q:test:C5:en:4}} contra {{q:test:C3:en:4}}) e até do BM25 sozinho ({{q:test:A1:en:4}}). O alemão e o francês seguem o mesmo padrão, com o BM25 traduzido (A5).

### 6.3 Complementaridade dos dois sistemas da primeira fase

Cada tabela conta as afirmações com o artigo certo no top 5 dos dois sistemas, de um só ou de nenhum. O oráculo fica com o melhor dos dois em cada afirmação.

{{table:complementarity_test}}

{{table:complementarity_dev}}

O BM25 e o BGE-M3 acertam em afirmações diferentes. Nas afirmações inglesas do teste, {{comp:test:C1-C2:en:only_C1}} têm o artigo certo só no top 5 do BM25 e {{comp:test:C1-C2:en:only_C2}} só no do BGE-M3. Se fosse possível escolher o melhor dos dois em cada afirmação, o MRR@5 seria {{compf:test:C1-C2:en:oracle_mrr}}. O RRF (C3) chega a {{mrr:test:C3:en}}, mais do que qualquer das suas entradas.

O Qwen3 também perde algumas. Traz o artigo certo para o top 5 em muitas afirmações que o C3 falhava, mas tira-o de lá noutras, e em inglês, no teste, {{comp:test:C3-C5:en:only_C5}} afirmações são encontradas só pelo C5 e {{comp:test:C3-C5:en:only_C3}} só pelo C3.

## 7. PI2: metadados e @menções

### 7.1 Quantas afirmações têm uma pista

Considerámos que uma afirmação menciona a revista quando contém um dos seguintes elementos:
- o nome completo da revista, em maiúsculas ou minúsculas
- a sigla das suas palavras, como NEJM ou PNAS
- uma sigla que faça parte do nome, como BMJ ou JAMA
- um nome de uma só palavra, escrito exatamente assim, como Science ou medRxiv

Menciona um autor ou uma instituição quando contém uma palavra com maiúscula inicial que cumpra as três condições:
- aparece no campo dos autores do artigo certo
- é rara nos títulos e resumos (menos de 0,5% dos artigos)
- não é uma palavra comum a muitas afiliações, como University (menos de 5% dos campos de autores)

As duas regras são heurísticas.

{{table:cue_counts}}

Manter as @menções como palavras acrescenta muitas pistas de revista, porque menções como `@TheLancet` são nomes de revistas. Acrescenta poucas pistas de autores.

### 7.2 Efeito de cada alteração, com intervalos a 95%

Cada linha é a variação do MRR@5 oficial face ao mesmo sistema sem a alteração. Os intervalos vêm do bootstrap emparelhado por grupos. São os números da figura `pi2_metadados_delta`.

{{table:metadata_deltas}}

### 7.3 Truncagem a 512 tokens (BGE-M3)

Estes valores cobrem a coleção inteira, logo são iguais nos dois splits. Os tokens são contados com o tokenizador do BGE-M3, que deixa 510 tokens para o texto.

{{table:truncation}}

Em 20% dos artigos o título + resumo já enche os 512 tokens, e nesses o BGE-M3 nunca chega aos autores do B2. A revista vai no fim do texto do B4 e o BGE-M3 não a lê em 58,5% dos artigos. O BM25 não tem este limite, porque lê o texto inteiro.

### 7.4 Conclusões

Os autores prejudicam o BM25, com {{d:test:PI2:B2:B1}} no teste, o que é significativo, e {{d:dev:PI2:B2:B1}} no dev, que deixa de ser significativo depois da correção de Holm. Com as afirmações traduzidas, a perda é significativa nos dois splits ({{d:test:PI2 MT:B2t:C1}} no teste e {{d:dev:PI2 MT:B2t:C1}} no dev). A razão provável é o campo dos autores ser longo e cheio de nomes e de palavras de instituições que também coincidem com afirmações sem relação com o artigo. No BGE-M3, os autores ajudam um pouco, com {{d:test:PI2:B2-bge:B1-bge}} no teste, o que é significativo. No dev o efeito tem o mesmo sinal, mas não é significativo.

A revista ajuda um pouco o BM25, {{d:test:PI2:B3:B1}} no teste e {{d:dev:PI2:B3:B1}} no dev, significativo nos dois. Com as afirmações traduzidas, o ganho é {{d:test:PI2 MT:B3t:C1}}. No BGE-M3, o efeito da revista não é significativo.

Os ganhos vêm das afirmações que têm uma pista. Os valores abaixo são do teste, com os idiomas juntos (o apêndice E separa-os):
- Nas afirmações que mencionam a revista, o BM25 com as afirmações traduzidas tem {{sub:test:venue:B3t:with}} com o campo da revista (B3t), contra {{sub:test:venue:C1:with}} sem ele (C1). Nas outras afirmações os dois ficam quase iguais, com {{sub:test:venue:B3t:without}} e {{sub:test:venue:C1:without}}.
- Nas afirmações que mencionam um autor ou uma instituição, o BGE-M3 tem {{sub:test:authors:B2-bge:with}} com o campo dos autores e {{sub:test:authors:B1-bge:with}} sem ele.
- Estas afirmações são poucas, {{cue:test:venue}} com a revista e {{cue:test:authors}} com um autor ou uma instituição, o que limita o que os metadados podem acrescentar no total.

Manter as @menções como palavras ajuda um pouco o BM25 quando o texto do artigo tem metadados. No teste, B2m, B3m e B4m são todos significativos (B4m vs. B4 é {{d:test:PI2 @:B4m:B4}}), e no dev só o B4m o é ({{d:dev:PI2 @:B4m:B4}}). O BM25 sobre título + resumo e todas as variantes do BGE-M3 não mostram nenhuma mudança significativa.

O dev e o teste concordam na direção de todos os efeitos significativos. Alguns só são significativos no teste, que tem mais 64% de afirmações.

No dev, que é onde o sistema é escolhido, nenhuma alteração de metadados compensa: nenhuma é significativa no BGE-M3, e os ganhos do BM25 ficam abaixo de 0,01. Daí que o C1 e o C2 tenham ficado com título + resumo, como fixado depois do bloco A.

## 8. PI3: fusão e reordenação

### 8.1 Fusão

O RRF é melhor do que as suas duas entradas, nos dois splits. No teste ganha {{d:test:PI3:C3:C1}} sobre o C1 e {{d:test:PI3:C3:C2}} sobre o C2. No dev, ganha {{d:dev:PI3:C3:C1}} e {{d:dev:PI3:C3:C2}}.

A fusão também põe mais artigos certos entre os 100 candidatos. No teste, o Recall@100 é {{rec:test:C3:100}} no C3, contra {{rec:test:C1:100}} no C1 e {{rec:test:C2:100}} no C2. Esse Recall@100 é o teto de qualquer reranker, porque em {{fail:test:C5:gold_not_in_candidates}} afirmações do teste o artigo certo não está entre os candidatos.

### 8.2 Recall@k (média dos idiomas)

C1-C3 são rankings da primeira fase. C4 e C5 só reordenam os 100 candidatos de C3, e o seu Recall@100 é igual ao de C3. O apêndice C tem os valores de cada idioma.

Teste:

{{table:recall_test}}

Dev:

{{table:recall_dev}}

### 8.3 O que a reordenação acrescenta, por idioma

MRR@5 de cada reranker menos o de C3:

{{table:reranker_gain}}

- O Qwen3 (C5) melhora todos os idiomas nos dois splits, sobretudo o alemão e o francês.
- O bge-reranker com a consulta bilingue (C4) ganha um pouco em inglês e perde 0,11 a 0,18 em alemão e francês.
- O bge-reranker com a consulta em inglês (C4-en) melhora todos os idiomas, mas menos do que o Qwen3.

### 8.4 Idioma da consulta: bilingue vs. só inglês

{{table:query_language}}

- Em inglês a consulta é a mesma e Δ = 0.
- No bge-reranker-v2-m3, uma consulta só em inglês ganha {{dl:test:C4-en:C4:de}} em alemão e {{dl:test:C4-en:C4:fr}} em francês no teste ({{dl:dev:C4-en:C4:de}} e {{dl:dev:C4-en:C4:fr}} no dev).
- No Qwen3, o idioma da consulta não faz uma diferença significativa.

A experiência C4-en foi desenhada no dev depois de o C4 falhar, pelo que o seu resultado no dev é exploratório e o do teste serve de confirmação.

### 8.5 Afirmações que um reranker melhora, deixa iguais ou piora

RR de cada afirmação depois da reordenação, comparado com o RR em C3:

{{table:wins}}

### 8.6 Porque é que o artigo certo fica de fora

{{table:failures}}

No teste, o C5 deixa o artigo certo fora do top 5 em {{fail:test:C5:misses}} afirmações. Em {{fail:test:C5:gold_not_in_candidates}} delas o artigo certo nem está entre os 100 candidatos de C3, e nenhum reranker o podia ter encontrado. As outras {{fail:test:C5:gold_in_candidates_ranked_below_5}} são erros da reordenação. A maior fonte de erros do melhor sistema passou a ser a primeira fase.

As matrizes de transição (apêndice D) mostram para onde vai o artigo certo. No teste, por exemplo, o C4 empurra {{tr:test:C4:1:6-20}} artigos certos da posição 1 em C3 para as posições 6-20 e {{tr:test:C4:1:21-100}} para as posições 21-100. O C5 faz o mesmo a menos artigos, {{tr:test:C5:1:6-20}} para 6-20 e {{tr:test:C5:1:21-100}} para 21-100.

## 9. Posição no leaderboard

O leaderboard oficial é a tabela "evaluation phase", com 37 equipas, em <https://checkthat.gitlab.io/clef2026/task1/>, copiada para [paper/leaderboard.md](paper/leaderboard.md) a 6 de dezembro. A tabela mostra onde ficariam os nossos resultados no teste: a posição pela média oficial e, entre parênteses, a posição em cada coluna de idioma.

{{table:leaderboard}}

- A média do leaderboard é a média simples de De, En e Fr, como a nossa.
- As equipas submeteram durante a campanha, sem as etiquetas do teste. Nós avaliámos depois de as etiquetas serem publicadas, mas não escolhemos nada no teste. A posição serve apenas de indicação.
- O C5 é o sistema escolhido no dev entre as configurações planeadas. O C5-en tem mais 0,002 no teste, mas não foi o sistema escolhido no dev, e a diferença não é significativa.
- O C9 foi corrido depois, com pesos fixados no dev. Tem {{mean:test:C9}} no teste e ficaria na {{rank:C9}}.ª posição.
- O C6, o C7 e o C8 não entram nesta tabela, porque só foram corridos no dev. A estimativa para o teste do C6 daria a {{est:C6:point}}.ª posição ({{est:C6:best}}.ª a {{est:C6:worst}}.ª), a do C8 a {{est:C8:point}}.ª e a do C7 a {{est:C7:point}}.ª (secção 10.2).
- Uma submissão tardia (AKSH, 0,5200), feita antes da publicação das etiquetas, aparece à parte em [paper/leaderboard.md](paper/leaderboard.md) e não entra nesta classificação.

## 10. Variantes C6-C9

Corremos estas quatro variantes depois de analisar C1-C5, todas sobre os mesmos 100 candidatos da fusão C3 e sem afinar nenhum modelo. Os intervalos de confiança e os testes de permutação são calculados como nas secções 4 e 5, e a família das variantes está na secção 5.6.

O tempo de GPU não chegou para tudo. O reranker de 4B levou cerca de 9 horas nas 4 993 afirmações do dev, e no teste, com 8 172, seriam cerca de 17 horas e meia. O C7 e o C8, a 1024 tokens, levariam cerca de 6 horas cada um no teste. Por isso o C6, o C7 e o C8 ficaram só no dev, e no teste repetimos apenas o C9, que no dev tinha sido o melhor dos modelos de 0,6B. Os pesos do C9 foram escolhidos no dev e aplicados no teste sem nova procura.

### 10.1 Resultados

A referência no dev é o C5, {{mean:dev:C5}}. No teste, o C5 tem {{mean:test:C5}}.

| ID | O que muda | Split | EN | DE | FR | Média | IC 95% | Δ face ao C5 | p (Holm) |
|---|---|---|---:|---:|---:|---:|---|---:|---:|
| C7 | Qwen3-0.6B, contexto de 1024 tokens, título + resumo | dev | {{mrr:dev:C7:en}} | {{mrr:dev:C7:de}} | {{mrr:dev:C7:fr}} | {{mean:dev:C7}} | {{ci:dev:C7}} | {{d:dev:Variantes:C7:C5}} | {{ph:dev:Variantes:C7:C5}} |
| C8 | C7, com revista e nomes dos autores antes do resumo | dev | {{mrr:dev:C8:en}} | {{mrr:dev:C8:de}} | {{mrr:dev:C8:fr}} | {{mean:dev:C8}} | {{ci:dev:C8}} | {{d:dev:Variantes:C8:C5}} | {{ph:dev:Variantes:C8:C5}} |
| C9 | soma ponderada de BM25, BGE-M3 e Qwen3-0.6B ({{w:bm25}} / {{w:bge-m3}} / {{w:qwen}}) | dev | {{mrr:dev:C9:en}} | {{mrr:dev:C9:de}} | {{mrr:dev:C9:fr}} | {{mean:dev:C9}} | {{ci:dev:C9}} | {{d:dev:Variantes:C9:C5}} | {{ph:dev:Variantes:C9:C5}} |
| C6 | Qwen3-Reranker-4B, 512 tokens, título + resumo | dev | {{mrr:dev:C6:en}} | {{mrr:dev:C6:de}} | {{mrr:dev:C6:fr}} | {{mean:dev:C6}} | {{ci:dev:C6}} | {{d:dev:Variantes:C6:C5}} | {{ph:dev:Variantes:C6:C5}} |
| C9 | os mesmos pesos | teste | {{mrr:test:C9:en}} | {{mrr:test:C9:de}} | {{mrr:test:C9:fr}} | {{mean:test:C9}} | {{ci:test:C9}} | {{d:test:Variantes:C9:C5}} | {{ph:test:Variantes:C9:C5}} |

- C7. Alargar o contexto de 512 para 1024 tokens acrescenta {{d:dev:Variantes:C7:C5}} no dev, uma diferença que não é significativa. O Recall@5 médio passa de {{r5:dev:C5}} para {{r5:dev:C7}} e o nDCG@5 de {{nd5:dev:C5}} para {{nd5:dev:C7}}. O ganho existe nos três idiomas e é pequeno.
- C8. A revista e os nomes dos autores ficam antes do resumo, com rótulo e sem as afiliações. No dev, o C8 tem {{d:dev:Variantes:C8:C7}} face ao C7 (p (Holm) = {{ph:dev:Variantes:C8:C7}}) e {{d:dev:Variantes:C8:C5}} face ao C5. Face ao C7, por idioma: inglês {{dl:dev:C8:C7:en}}, alemão {{dl:dev:C8:C7:de}} e francês {{dl:dev:C8:C7:fr}}. O Recall@5 médio é {{r5:dev:C8}} e o nDCG@5 médio é {{nd5:dev:C8}}. Como o modelo corta o fim do texto, estes campos, escritos no início, ficam sempre dentro do limite.
- C9. As pontuações do BM25 (C1), do BGE-M3 (C2) e do Qwen3-0.6B a 512 tokens são normalizadas de 0 a 1 dentro dos 100 candidatos de cada afirmação e somadas com pesos fixos. A grelha de 0,1 no dev, com 66 combinações, escolheu {{w:bm25}} / {{w:bge-m3}} / {{w:qwen}}. Sozinho, dentro desses candidatos, o Qwen3 tem 0,5930, o BGE-M3 0,4871 e o BM25 0,4479. A soma chega a {{mean:dev:C9}} no dev (Recall@5 {{r5:dev:C9}}, nDCG@5 {{nd5:dev:C9}}). Os pesos foram escolhidos neste mesmo split. No teste, sem nova procura, a média é {{mean:test:C9}}. Face ao C5, por idioma: inglês {{dl:test:C9:C5:en}}, alemão {{dl:test:C9:C5:de}} e francês {{dl:test:C9:C5:fr}}. O Recall@5 médio é {{r5:test:C9}} e o nDCG@5 médio é {{nd5:test:C9}}. Ficaria na {{rank:C9}}.ª posição entre 37 equipas, entre varytrieval (0,6388) e FELLA (0,5961).
- C6. Os mesmos candidatos e o mesmo texto do C5, com o `Qwen/Qwen3-Reranker-4B`. No dev é o melhor resultado: {{mean:dev:C6}}, {{d:dev:Variantes:C6:C5}} face ao C5 e {{d:dev:Variantes:C6:C9}} face ao C9 (p (Holm) = {{ph:dev:Variantes:C6:C9}}). O Recall@5 médio é {{r5:dev:C6}} e o nDCG@5 médio é {{nd5:dev:C6}}. O teste não foi corrido.

O BM25 e o BGE-M3 do C9 são o C1 e o C2: afirmação traduzida no BM25, afirmação original seguida da tradução no BGE-M3, título e resumo nos dois. A revista no BM25 e os autores no BGE-M3 tinham ganhos abaixo de 0,01 e não entram.

### 10.2 Estimativa no teste do C6, do C7 e do C8

O C6, o C7 e o C8 não foram avaliados no teste. Para os situar no leaderboard, o `experiments/estimate_test.py` estima o seu MRR@5 no teste a partir do dev, com o C5 como âncora, porque o C5 foi corrido nos dois splits. O resultado fica em `results/analysis/test/estimate.json`.

- Em cada idioma, as afirmações são agrupadas pela posição do artigo certo na ordenação do C5 (`rank_100`): 1, 2-5, 6-20, 21-100 e fora dos 100 candidatos.
- O RR médio do sistema em cada grupo, medido no dev, é ponderado pela proporção de afirmações desse grupo no teste. A média dos três idiomas dá a estimativa.
- O método supõe que, para a mesma posição no C5, o sistema se comporta da mesma forma nos dois splits. A diferença de dificuldade entre os splits entra através do C5.
- O intervalo a 95% vem de 2 000 reamostragens dos artigos, feitas nos dois splits ao mesmo tempo (semente 13). A posição usa o leaderboard da secção 9, e o intervalo de posições vem dos limites do intervalo.

{{table:estimate}}

Para verificar o método, aplicámo-lo a cinco sistemas que também têm teste. A tabela compara-o com o valor do dev sem correção e com uma alternativa mais simples, o desvio por idioma, que soma ao dev de cada idioma a variação do C5 entre o dev e o teste.

{{table:estimate_checks}}

- A estimativa ficou sempre abaixo do valor medido. O erro foi de {{esterr:C9:transfer}} no C9, {{esterr:C5-en:transfer}} no C5-en e {{esterr:C3:transfer}} no C3.
- Nos dois sistemas com o bge-reranker, o C4-en e o C4, o erro foi maior ({{esterr:C4-en:transfer}} e {{esterr:C4:transfer}}), e o valor do dev sem correção ficou mais perto do teste.
- O C6 usa um Qwen3-Reranker, como o C9 e o C5-en, em que o erro foi pequeno. O seu valor no dev, sem correção, daria a mesma posição.

## 11. Figuras

Cada figura está em `results/figures/dev/` e em `results/figures/test/`, em PNG (300 dpi) e PDF. Os rótulos estão em português, para o nosso artigo.

| Ficheiro | O que mostra |
|---|---|
| `bloco_a_mrr_por_lingua` | MRR@5 por idioma de A1-A7, com uma linha para a média dos idiomas |
| `pi1_sobreposicao_lexical` | MRR@5 por quartil de sobreposição lexical, um painel por idioma, para A5, A7 e C5 |
| `pi2_metadados_delta` | Variação do MRR@5 com cada campo de metadados e com as @menções mantidas, com intervalos a 95%, para o BM25 e o BGE-M3 |
| `pi3_recall_por_profundidade` | Recall@k de C1, C2 e C3 para k = 1 a 100, com C4, C4-en e C5 em k = 5 |
| `pi3_reordenacao_por_lingua` | MRR@5 por idioma de C3, C4, C4-en, C5 e C5-en |

## 12. Ressalvas e limitações

- Nenhum modelo foi afinado (fine-tuning), e o split train nunca foi usado.
- Algumas experiências foram acrescentadas depois de ver resultados:
  - C4-en e C5-en foram acrescentadas depois de o C4 falhar no dev, e os seus resultados no dev são exploratórios. O resultado no teste, obtido sem mudar nenhuma escolha, confirma-os.
  - Duas comparações do PI3 foram acrescentadas à família depois de vistos os resultados.
  - As variantes C6-C9 foram desenhadas depois de analisados C1-C5. Os pesos do C9 foram escolhidos no dev, por isso o seu resultado no dev é otimista, ao contrário do do teste.
- A posição no leaderboard é só indicativa. Foi calculada depois da campanha, com as etiquetas publicadas, e não submetemos nada.
- Os valores do C6, do C7 e do C8 no teste foram estimados a partir do dev (secção 10.2). O método foi verificado em cinco sistemas com teste conhecido, e ficou sempre abaixo do valor medido.
- Truncagem:
  - O BGE-M3 e os rerankers leem 512 tokens, no máximo (o C7 e o C8, 1024). Cerca de 20% dos textos título + resumo são mais longos do que 512.
  - O Qwen3 gasta 73 desses tokens com a instrução e o chat template.
  - O BGE-M3 nunca lê os autores de 20% dos artigos do B2 nem a revista de 58,5% dos artigos do B4.
- Os metadados só foram testados na primeira fase (bloco B) e não entram no C5. O C8 passa-os ao reranker, mas só foi corrido no dev.
- A qualidade da tradução não foi medida. No alemão e no francês, a sobreposição lexical é medida sobre a tradução automática.
- As contagens de afirmações que mencionam uma revista ou um autor são aproximadas, porque os detetores de pistas são heurísticas.
- Estatística:
  - A correção de Holm é feita dentro de cada família, e os intervalos não são ajustados para comparações múltiplas.
  - Alguns efeitos são significativos no teste mas não no dev, porque o teste tem mais afirmações. A direção é a mesma nos dois splits.

---

## Apêndice A: MRR@5 oficial por idioma, com intervalos a 95%

Teste:

{{table:ci_test}}

Dev:

{{table:ci_dev}}

## Apêndice B: Recall@5 e nDCG@5 por idioma

Teste:

{{table:recall_detail_test}}

Dev:

{{table:recall_detail_dev}}

## Apêndice C: Recall@k por idioma

Teste:

{{table:recall_by_language_test}}

Dev:

{{table:recall_by_language_dev}}

## Apêndice D: para onde a reordenação leva o artigo certo

As linhas dão a posição do artigo certo em C3, e as colunas a posição depois da reordenação. A classe ">100" quer dizer que o artigo certo não está entre os candidatos, por isso fica lá.

Teste:

{{table:transitions_test}}

Dev:

{{table:transitions_dev}}

## Apêndice E: afirmações com e sem uma pista de metadados

MRR@5 de cada sistema nas afirmações que têm a pista e nas que não a têm. As colunas "todos" juntam os idiomas e refletem sobretudo o inglês.

Teste:

{{table:cue_subsets_test}}

Dev:

{{table:cue_subsets_dev}}
