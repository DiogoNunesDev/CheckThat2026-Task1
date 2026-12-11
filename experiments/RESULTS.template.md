# CheckThat! 2026, tarefa 1 — resultados, comparações e alterações

Este ficheiro regista tudo o que o projeto produziu até 7 de dezembro de 2026:
- os resultados finais no dev e no teste, e todos os testes de significância
- a análise de erros de cada pergunta de investigação
- a posição que os sistemas teriam no leaderboard oficial
- quanto as correções da auditoria mudaram os resultados
- todas as alterações feitas ao repositório desde o commit `5fd9920` (29 de novembro)

O ficheiro é gerado por `experiments/build_results_md.py` a partir de `experiments/RESULTS.template.md`, que tem o texto. As tabelas e a maior parte dos números do texto vêm de `results/analysis/<split>/analysis.json`, `results/metrics/`, `results/logs/run_all.log` e do commit `5fd9920`; nenhum número das tabelas foi escrito à mão. Depois de uma nova corrida, `python experiments/build_results_md.py` volta a escrevê-lo. O ficheiro não cita nenhuma afirmação nem nenhum resumo, porque o dataset não pode ser partilhado.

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
10. Efeito das correções da auditoria (antes vs. depois)
11. Alterações ao repositório
12. A corrida completa
13. Figuras
14. Ressalvas e limitações
15. O que falta
16. Variantes seguintes (dezembro de 2026)

Apêndices:
- A: intervalos de confiança por idioma
- B: Recall@5 e nDCG@5 por idioma
- C: Recall@k por idioma
- D: matrizes de transição
- E: afirmações com e sem uma pista de metadados

---

## 1. Resultados principais

- **Sistema final: C5.** O BM25 pesquisa com a afirmação traduzida para inglês, e o BGE-M3 com a afirmação original seguida da tradução. O RRF funde os 100 primeiros de cada um, e o Qwen3-Reranker-0.6B reordena esses 100 candidatos. O C5 foi escolhido no dev, onde tem **{{mean:dev:C5}}**, o melhor resultado de C1–C5. As variantes C6–C9, corridas depois, estão na secção 16. O C6 é mais alto no dev, mas esse modelo não foi corrido no teste.
- **Teste: {{mean:test:C5}}** de MRR@5 oficial, com intervalo de confiança a 95% {{ci:test:C5}}: EN {{mrr:test:C5:en}}, DE {{mrr:test:C5:de}}, FR {{mrr:test:C5:fr}}.
  - Ficaria na **{{rank:C5}}.ª posição entre 37** equipas, entre BoPC e Cobalt. A comparação é só indicativa, porque avaliámos depois de publicadas as etiquetas do teste e nunca submetemos.
- **O que explica o resultado** (teste, média oficial; todas as diferenças abaixo são significativas depois da correção de Holm, exceto quando se indica o p):
  - A recuperação densa multilingue é melhor do que o BM25 sobre as afirmações originais (BGE-M3: {{d:test:PI1:A4:A1}}). Traduzir as afirmações recupera a maior parte do que o BM25 perde em alemão e francês ({{d:test:PI1:A5:A1}}).
  - Fundir o BM25 e o BGE-M3 é melhor do que cada um deles: {{d:test:PI3:C3:C1}} sobre o BM25 e {{d:test:PI3:C3:C2}} sobre o BGE-M3.
  - Reordenar com o Qwen3 acrescenta {{d:test:PI3:C5:C3}} à fusão.
  - Com a consulta bilingue, o bge-reranker-v2-m3 é *pior* do que não reordenar (C4 − C3 = {{d:test:PI3:C4:C3}}). A perda está toda no alemão e no francês. Com uma consulta só em inglês ganha {{d:test:PI3:C4-en:C3}}: o que o prejudicava era misturar dois idiomas na mesma consulta.
  - O idioma da consulta não afeta o Qwen3: C5-en − C5 = {{d:test:PI3:C5-en:C5}}, p = {{p:test:PI3:C5-en:C5}}.
  - Os metadados mudam os resultados em cerca de 0,02, no máximo. Os autores prejudicam o BM25 ({{d:test:PI2:B2:B1}}) e ajudam um pouco o BGE-M3 ({{d:test:PI2:B2-bge:B1-bge}}); a revista ajuda um pouco o BM25 ({{d:test:PI2:B3:B1}}). Só {{cue:test:venue}} afirmações do teste nomeiam a revista do artigo certo, e {{cue:test:authors}} nomeiam um dos seus autores ou uma das suas instituições.
- **As correções da auditoria quase não mudaram os resultados no dev.**
  - Primeira fase: ±0,0005, no máximo.
  - C3: {{old:C3:delta}}.
  - C5: {{old:C5:delta}} (p = {{old:C5:p}}).

  As correções importam porque os resultados vêm agora de código sem erros conhecidos, não porque tenham mudado as conclusões.

## 2. Tarefa, dados e avaliação

Cada afirmação de uma rede social está em inglês, alemão ou francês. O sistema tem de encontrar o único artigo científico a que a afirmação se refere, numa coleção comum de 10 000 artigos em inglês. Cada artigo tem título, resumo, autores com afiliações e revista.

Afirmações avaliadas:

{{table:data}}

Segundo [paper/dados_e_preprocessamento.md](paper/dados_e_preprocessamento.md):
- O split train (14 977 afirmações EN, 1 460 DE e 2 807 FR) **não foi usado**: todos os sistemas aqui são zero-shot.
- Dentro de cada idioma, train, dev e teste não partilham artigos.
- Em inglês há cerca de cinco afirmações por artigo; em alemão e francês, perto de uma.
- As afirmações do dev apontam para 800 (EN), 300 (DE) e 500 (FR) artigos distintos; as do teste, para 1 074, 645 e 826.

**Métricas**
- MRR@5 por idioma. A pontuação oficial é a média simples dos três idiomas, por isso o alemão e o francês contam tanto como o inglês, apesar de o inglês ter 78% das afirmações do dev e 74% das do teste.
- Também se apresentam o Recall@5 e o nDCG@5. Com um só artigo certo, nDCG@5 = 1/log2(1 + posição) quando o artigo está no top 5.
- Cada ranking guarda também a posição do artigo certo entre os 100 primeiros (`rank_100`). Isso dá o recall da primeira fase e o teto que a reordenação não pode ultrapassar.

**Estatística**, como em [paper/metodologia.md](paper/metodologia.md):
- As afirmações sobre o mesmo artigo não são independentes, por isso a unidade de reamostragem é o artigo certo, dentro de cada idioma.
- Os intervalos a 95% são os percentis de um bootstrap por grupos com 2 000 reamostragens.
- As comparações usam um teste de permutação emparelhado e bilateral, também por grupos, com 10 000 trocas de sinal: p = (1 + n.º de trocas com |Δ| pelo menos igual ao |Δ| observado) / 10 001, por isso o menor p possível é cerca de 0,0001.
- Os intervalos e os testes usam a média oficial.
- Os valores-p são corrigidos com o método de Holm dentro de cada família: PI1 (10 comparações), PI2 (6), PI2 @ (8), PI2 MT (6) e PI3 (9). A semente aleatória é 13.

**Uso do teste.** Todos os modelos, representações da afirmação e representações do artigo de C1–C5 foram escolhidos no dev. O split de teste serviu só para relatar resultados.

## 3. Sistemas e experiências

O sistema tem duas fases. Primeiro, o BM25 e um modelo denso devolvem 100 artigos cada um, e o Reciprocal Rank Fusion (RRF) junta as duas listas. Depois, um reranker reordena os 100 candidatos fundidos. Os blocos A e B estudam a primeira fase; o bloco C estuda a fusão e a reordenação.

**Componentes**
- **BM25**, implementado de raiz:
  - k1 = 1,5 e b = 0,75, com o IDF do Lucene, log(1 + (N − df + 0,5)/(df + 0,5)).
  - O texto passa a minúsculas e é partido em sequências de letras e dígitos. Saem as palavras de um carácter e uma lista curta de stopwords: a do inglês nos artigos e a do idioma da afirmação nas afirmações (a do inglês depois da tradução). Não há stemming.
  - Cada palavra da consulta conta uma vez. Os empates vão para o `pubkey` mais pequeno.
  - O top 5 é completado com artigos sem pontuação, para o avaliador oficial receber sempre cinco respostas. Esses artigos nunca entram na fusão.
- **Recuperação densa**:
  - `intfloat/multilingual-e5-base` e `intfloat/multilingual-e5-large`, com os seus prefixos `query:`/`passage:`, e `BAAI/bge-m3` (só o vetor denso).
  - As entradas são truncadas a 512 tokens e os vetores são normalizados.
  - A pesquisa é exata, sobre os 10 000 artigos. Os empates vão para o `pubkey` mais pequeno.
- **Tradução**: MarianMT (`Helsinki-NLP/opus-mt-de-en`, `opus-mt-fr-en`), beam search com 4 feixes, no máximo 256 tokens na entrada e na saída.
  - Há três representações da afirmação: a original, a tradução e a bilingue (a original seguida da tradução).
  - As afirmações inglesas nunca mudam.
- **Representações do artigo** (bloco B): título + resumo (B1), mais os autores (B2), mais a revista (B3) ou mais os dois (B4). Os campos são juntados por esta ordem, com espaços e sem rótulos; o campo dos autores inclui as afiliações.
- **@menções**: a limpeza tira as @menções. B1m–B4m mantêm-nas como palavras: `@TheLancet` fica "The Lancet" e `@Karl_Lauterbach` fica "Karl Lauterbach". A menção anonimizada `@user` sai sempre.
- **Fusão (C3)**: RRF com k = 60 sobre os 100 primeiros de cada lista.
  - Os empates são frequentes: um artigo em 1.º lugar numa só das listas vale 1/61, seja qual for a lista.
  - Os empates vão para a melhor posição no modelo denso, depois para a melhor posição no BM25 e, por fim, para o `pubkey` mais pequeno.
- **Reordenação**: os rerankers reordenam os 100 candidatos de C3, lendo título + resumo.
  - A entrada é truncada a 512 tokens: a afirmação fica com 256, no máximo, e o artigo com o resto.
  - Os empates mantêm a ordem de C3.
  - **C4** usa o `BAAI/bge-reranker-v2-m3`, um cross-encoder multilingue, em meia precisão (fp16); a pontuação é o logit do par.
  - **C5** usa o `Qwen/Qwen3-Reranker-0.6B`, um modelo de linguagem usado como classificador sim/não.
    - O modelo corre em meia precisão (fp16), com o seu formato de conversa e um bloco `<think>` vazio.
    - A instrução é "Given a social-media claim, retrieve the scientific paper it refers to."; a instrução e o formato de conversa ocupam 73 dos 512 tokens.
    - A pontuação é log P(yes) − log P(no), calculada em precisão simples (float32).
  - **Consulta.** C4 e C5 usam a afirmação bilingue (nas afirmações inglesas, a própria afirmação). C4-en e C5-en usam só a tradução inglesa, por isso as suas linhas inglesas são iguais às de C4 e C5 e são reutilizadas.

**Experiências**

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
| B1m–B4m (e -bge) | como B1–B4 | original, com as @menções mantidas como palavras | como B1–B4 |
| B2t–B4t (e -bge) | como B2–B4 | como C1 no BM25, como C2 no BGE-M3 | como B2–B4 |
| C1 | BM25 (igual a A5, o melhor BM25) | tradução inglesa | título + resumo |
| C2 | BGE-M3 (igual a A7, o melhor modelo denso) | original + tradução | título + resumo |
| C3 | RRF de C1 e C2, 100 primeiros de cada | como C1 e C2 | título + resumo |
| C4 | C3 reordenado pelo bge-reranker-v2-m3 | consulta bilingue | título + resumo |
| C4-en | C3 reordenado pelo bge-reranker-v2-m3 | consulta em inglês | título + resumo |
| C5 | C3 reordenado pelo Qwen3-Reranker-0.6B | consulta bilingue | título + resumo |
| C5-en | C3 reordenado pelo Qwen3-Reranker-0.6B | consulta em inglês | título + resumo |

B1t seria igual a C1 e C2, por isso não foi corrida. Cada experiência grava `results/metrics/<ID>.json` e `results/rankings/<ID>.jsonl` no dev, e os mesmos ficheiros em `test/` no teste.

## 4. Resultados no teste e no dev

MRR@5 oficial por idioma, a média oficial com o seu intervalo a 95%, e o Recall@5 e o nDCG@5 em média dos três idiomas. Os apêndices A e B dão os intervalos, o Recall@5 e o nDCG@5 de cada idioma.

### 4.1 Teste

{{table:results_test}}

### 4.2 Dev

{{table:results_dev}}

### 4.3 Dev vs. teste

{{table:dev_vs_test}}

- Todos os sistemas da primeira fase têm um resultado um pouco mais baixo no teste do que no dev: entre 0,001 e 0,018 a menos.
- A ordem dos sistemas principais é a mesma nos dois splits: A1 < C4 < C1 < C2 < C3 < C4-en < C5 e C5-en. A única troca é entre C5 e C5-en, cuja diferença não é significativa em nenhum dos splits.
- A reordenação muda o resultado um pouco menos no teste do que no dev:
  - C5 − C3 é {{dm:test:C5:C3}} no teste e {{dm:dev:C5:C3}} no dev.
  - A perda do C4 face a C3 é {{dm:test:C4:C3}} no teste e {{dm:dev:C4:C3}} no dev.

## 5. Testes de significância

Δ é o primeiro sistema menos o segundo, na média oficial. O p é bilateral, e o p (Holm) é corrigido dentro da família; a **negrito**, os p (Holm) abaixo de 0,05. Com 10 000 permutações o menor p é 0,0001, que o método de Holm multiplica pelo tamanho da família: daí os muitos valores entre 0,0006 e 0,0010.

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

As duas últimas linhas, C4-en vs. C3 e C5 vs. C4-en, foram acrescentadas depois de vistos os resultados de C4-en; o [paper/metodologia.md](paper/metodologia.md) di-lo.

## 6. PI1: recuperação lexical vs. densa, e sobreposição lexical

### 6.1 Bloco A

- **O BM25 sobre as afirmações originais (A1)** só funciona em inglês: EN {{mrr:test:A1:en}}, DE {{mrr:test:A1:de}}, FR {{mrr:test:A1:fr}} no teste, porque os artigos estão em inglês.
- **Traduzir as afirmações (A5)** sobe o BM25 para {{mrr:test:A5:de}} em alemão e {{mrr:test:A5:fr}} em francês, um ganho de {{d:test:PI1:A5:A1}} na média oficial.
- **Os modelos densos multilingues não precisam da tradução.**
  - O BGE-M3 sobre as afirmações originais (A4) já chega a {{mean:test:A4}}.
  - A afirmação bilingue (A7) acrescenta {{d:test:PI1:A7:A4}} (significativo nos dois splits).
  - A tradução sozinha (A6) acrescenta {{d:test:PI1:A6:A4}}, que só é significativo no teste.
  - A7 vs. A6 não é significativo em nenhum dos splits.
- **Tamanho do modelo.** O mE5-large é melhor do que o mE5-base ({{d:test:PI1:A3:A2}}). BGE-M3 vs. mE5-large não é significativo em nenhum dos splits ({{d:dev:PI1:A4:A3}} no dev, {{d:test:PI1:A4:A3}} no teste).
- **O inglês é a exceção.** Em inglês, o BM25 é tão bom como o BGE-M3, ou melhor (teste: {{mrr:test:A1:en}} vs. {{mrr:test:A4:en}}; dev: {{mrr:dev:A1:en}} vs. {{mrr:dev:A4:en}}). A vantagem do modelo denso vem toda do alemão e do francês.

### 6.2 MRR@5 por sobreposição lexical

A **sobreposição lexical** é a fração das palavras de conteúdo da afirmação, em inglês, que também aparecem no título + resumo do artigo certo. As palavras de conteúdo vêm do tokenizador do BM25, sem stopwords. Nas afirmações alemãs e francesas, o texto inglês é a tradução do MarianMT.

As afirmações de cada idioma são divididas em quartis de sobreposição; uma afirmação no limite entre dois quartis fica no de baixo. O ρ de Spearman é a correlação entre a sobreposição de uma afirmação e o seu reciprocal rank (RR: o inverso da posição do artigo certo, se estiver no top 5, e 0 se não estiver).

As linhas A1 do alemão e do francês usam a afirmação original, mas a sobreposição usa a sua tradução, por isso essas linhas não seguem os quartis.

{{table:overlap_test}}

{{table:overlap_dev}}

Conclusões (teste, inglês):
- **O BM25 depende muito mais da sobreposição do que o BGE-M3.**
  - O BM25 vai de {{q:test:A1:en:1}} no quartil mais baixo a {{q:test:A1:en:4}} no mais alto (ρ = {{rho:test:A1:en}}).
  - O BGE-M3 vai de {{q:test:A4:en:1}} a {{q:test:A4:en:4}} (ρ = {{rho:test:A4:en}}).
  - A recuperação densa ganha quando a sobreposição é baixa, e o BM25 quando é alta.
- **O Qwen3 (C5) ganha mais onde a sobreposição é baixa**: {{q:test:C5:en:1}} no quartil mais baixo, contra {{q:test:C3:en:1}} do C3.
  - No quartil mais alto, o C5 ({{q:test:C5:en:4}}) fica abaixo do C3 ({{q:test:C3:en:4}}) e do BM25 sozinho ({{q:test:A1:en:4}}).
- O alemão e o francês seguem o mesmo padrão, com o BM25 traduzido (A5).

### 6.3 Complementaridade dos dois sistemas da primeira fase

{{table:complementarity_test}}

{{table:complementarity_dev}}

- **O BM25 e o BGE-M3 acertam em afirmações diferentes.**
  - Nas afirmações inglesas do teste, {{comp:test:C1-C2:en:only_C1}} têm o artigo certo só no top 5 do BM25, e {{comp:test:C1-C2:en:only_C2}} só no do BGE-M3.
  - Escolher o melhor dos dois em cada afirmação daria {{compf:test:C1-C2:en:oracle_mrr}}. O RRF (C3) chega a {{mrr:test:C3:en}}, mais do que qualquer das suas entradas.
- **O Qwen3 também perde algumas afirmações.** Traz o artigo certo para o top 5 em muitas afirmações que o C3 falhava, mas tira-o de lá noutras. Em inglês, no teste, {{comp:test:C3-C5:en:only_C5}} afirmações são encontradas só pelo C5 e {{comp:test:C3-C5:en:only_C3}} só pelo C3.

## 7. PI2: metadados e @menções

### 7.1 Quantas afirmações têm uma pista

Uma afirmação **nomeia a revista** se contiver qualquer um destes:
- o nome completo da revista, em maiúsculas ou minúsculas
- a sigla das suas palavras, como NEJM ou PNAS
- uma sigla que faça parte do nome, como BMJ ou JAMA
- um nome de uma só palavra, escrito exatamente assim, como Science ou medRxiv

Uma afirmação **nomeia um autor ou uma instituição** se contiver uma palavra com maiúscula inicial que cumpra as três condições:
- aparece no campo dos autores do artigo certo
- é rara nos títulos e resumos (menos de 0,5% dos artigos)
- não é uma palavra comum a muitas afiliações, como University (menos de 5% dos campos de autores)

As duas regras são heurísticas. Testes: `test_venue_names_and_acronyms`, `test_no_match_inside_words_or_on_common_words` e `test_author_cue_needs_a_rare_word_of_the_authors_field`.

{{table:cue_counts}}

Manter as @menções como palavras acrescenta muitas pistas de revista, porque menções como `@TheLancet` nomeiam revistas. Acrescenta poucas pistas de autores.

### 7.2 Efeito de cada alteração, com intervalos a 95%

Cada linha é a variação do MRR@5 oficial face ao mesmo sistema sem a alteração. Os intervalos vêm do bootstrap emparelhado por grupos. São os números da figura `pi2_metadados_delta`.

{{table:metadata_deltas}}

### 7.3 Truncagem a 512 tokens (BGE-M3)

Estes valores cobrem a coleção inteira, por isso são iguais nos dois splits. Os tokens são contados com o tokenizador do BGE-M3, que deixa 510 tokens para o texto.

{{table:truncation}}

- 20% dos artigos já enchem os 512 tokens com o título + resumo, por isso o BGE-M3 nunca lê os seus autores no B2.
- O B4 põe a revista no fim, por isso o BGE-M3 nunca a lê em 58,5% dos artigos.
- O BM25 lê o texto inteiro, por isso vê todos os campos.

### 7.4 Conclusões

- **Autores.**
  - Prejudicam o BM25: {{d:test:PI2:B2:B1}} no teste, o que é significativo, e {{d:dev:PI2:B2:B1}} no dev, o que deixa de ser significativo depois da correção de Holm.
  - Com as afirmações traduzidas, a perda é significativa nos dois splits: {{d:test:PI2 MT:B2t:C1}} no teste e {{d:dev:PI2 MT:B2t:C1}} no dev.
  - A razão provável é o campo dos autores ser longo e cheio de nomes e de palavras de instituições que também coincidem com afirmações sem relação com o artigo.
  - Ajudam um pouco o BGE-M3: {{d:test:PI2:B2-bge:B1-bge}} no teste, o que é significativo. No dev o efeito tem o mesmo sinal, mas não é significativo.
- **Revista.** Ajuda um pouco o BM25: {{d:test:PI2:B3:B1}} no teste e {{d:dev:PI2:B3:B1}} no dev, significativo nos dois. Com as afirmações traduzidas, o ganho é {{d:test:PI2 MT:B3t:C1}}. No BGE-M3, o efeito da revista não é significativo.
- **Os ganhos vêm das afirmações que têm uma pista** (teste, todos os idiomas juntos; o apêndice E tem cada idioma):
  - Nas afirmações que nomeiam a revista, o BM25 com as afirmações traduzidas tem {{sub:test:venue:B3t:with}} com o campo da revista (B3t), contra {{sub:test:venue:C1:with}} sem ele (C1). Nas outras afirmações os dois ficam quase iguais: {{sub:test:venue:B3t:without}} e {{sub:test:venue:C1:without}}.
  - Nas afirmações que nomeiam um autor ou uma instituição, o BGE-M3 tem {{sub:test:authors:B2-bge:with}} com o campo dos autores e {{sub:test:authors:B1-bge:with}} sem ele.
  - Estas afirmações são poucas: {{cue:test:venue}} nomeiam a revista e {{cue:test:authors}} um autor ou uma instituição. Isso limita o que os metadados podem acrescentar no total.
- **Manter as @menções como palavras** ajuda um pouco o BM25 quando o texto do artigo tem metadados.
  - No teste, B2m, B3m e B4m são todos significativos; B4m vs. B4 é {{d:test:PI2 @:B4m:B4}}.
  - No dev, só o B4m é significativo ({{d:dev:PI2 @:B4m:B4}}).
  - O BM25 sobre título + resumo, e todas as variantes do BGE-M3, não mostram nenhuma mudança significativa.
- **Splits.** O dev e o teste concordam na direção de todos os efeitos significativos. Alguns efeitos só são significativos no teste, que tem mais 64% de afirmações.
- **Veredicto.** No dev, que é onde o sistema é escolhido, nenhuma alteração de metadados compensa:
  - Nenhuma é significativa no BGE-M3.
  - Os ganhos do BM25 ficam abaixo de 0,01.

  Por isso o C1 e o C2 ficam com título + resumo, como fixado depois do bloco A.

## 8. PI3: fusão e reordenação

### 8.1 Fusão

O RRF é melhor do que as suas duas entradas, nos dois splits. No teste ganha {{d:test:PI3:C3:C1}} sobre o C1 e {{d:test:PI3:C3:C2}} sobre o C2; no dev, {{d:dev:PI3:C3:C1}} e {{d:dev:PI3:C3:C2}}.

A fusão também põe mais artigos certos entre os 100 candidatos. No teste, o Recall@100 é {{rec:test:C3:100}} no C3, contra {{rec:test:C1:100}} no C1 e {{rec:test:C2:100}} no C2. É o teto de qualquer reranker: o artigo certo de {{fail:test:C5:gold_not_in_candidates}} afirmações do teste não está entre os candidatos.

### 8.2 Recall@k (média dos idiomas)

C1–C3 são rankings da primeira fase. C4 e C5 só reordenam os 100 candidatos de C3, por isso o seu Recall@100 é igual ao de C3. O apêndice C dá cada idioma.

Teste:

{{table:recall_test}}

Dev:

{{table:recall_dev}}

### 8.3 O que a reordenação acrescenta, por idioma

MRR@5 de cada reranker menos o de C3:

{{table:reranker_gain}}

- **O Qwen3 (C5)** melhora todos os idiomas nos dois splits, sobretudo o alemão e o francês.
- **O bge-reranker com a consulta bilingue (C4)** ganha um pouco em inglês e perde 0,11–0,18 em alemão e francês.
- **O bge-reranker com a consulta em inglês (C4-en)** melhora todos os idiomas, mas menos do que o Qwen3.

### 8.4 Idioma da consulta: bilingue vs. só inglês

{{table:query_language}}

- Em inglês a consulta é a mesma, por isso Δ = 0.
- **bge-reranker-v2-m3:** uma consulta só em inglês ganha {{dl:test:C4-en:C4:de}} em alemão e {{dl:test:C4-en:C4:fr}} em francês no teste ({{dl:dev:C4-en:C4:de}} e {{dl:dev:C4-en:C4:fr}} no dev).
- **Qwen3:** o idioma da consulta não faz uma diferença significativa.

A experiência C4-en foi desenhada no dev depois de o C4 falhar, por isso o seu resultado no dev é exploratório; a corrida no teste é a confirmação.

### 8.5 Afirmações que um reranker melhora, deixa iguais ou piora

RR de cada afirmação depois da reordenação, comparado com o RR em C3:

{{table:wins}}

### 8.6 Porque é que o artigo certo fica de fora

{{table:failures}}

- No teste, o C5 deixa o artigo certo fora do top 5 em {{fail:test:C5:misses}} afirmações.
  - Em {{fail:test:C5:gold_not_in_candidates}} delas, o artigo certo não está entre os 100 candidatos de C3, por isso nenhum reranker o podia ter encontrado.
  - As outras {{fail:test:C5:gold_in_candidates_ranked_below_5}} são erros da reordenação.
- A primeira fase é agora a maior fonte de erros do melhor sistema.
- As matrizes de transição (apêndice D) mostram para onde vai o artigo certo.
  - Por exemplo, no teste o C4 empurra {{tr:test:C4:1:6-20}} artigos certos da posição 1 em C3 para as posições 6–20, e {{tr:test:C4:1:21-100}} para as posições 21–100.
  - O C5 tira {{tr:test:C5:1:6-20}} artigos certos da posição 1 para as posições 6–20, e {{tr:test:C5:1:21-100}} para as posições 21–100.

## 9. Posição no leaderboard

O leaderboard oficial é a tabela "evaluation phase", com 37 equipas, em <https://checkthat.gitlab.io/clef2026/task1/>, copiada para [paper/leaderboard.md](paper/leaderboard.md) a 6 de dezembro. A tabela mostra onde ficariam os nossos resultados no teste: a posição pela média oficial e, entre parênteses, a posição em cada coluna de idioma.

{{table:leaderboard}}

- A média do leaderboard é a média simples de De, En e Fr, como a nossa.
- As equipas submeteram durante a campanha, sem as etiquetas do teste. Nós avaliámos depois de as etiquetas serem publicadas, mas não escolhemos nada no teste. A posição é indicativa, não um resultado oficial.
- O C5 é o sistema confirmado no teste. O C5-en tem mais 0,002 no teste, mas não foi o sistema escolhido no dev, e a diferença não é significativa.
- O C9, medido depois com pesos fixados no dev, tem 0,6048 no teste e ficaria em 13.º. O C6, o C7 e o C8 não entram nesta tabela: só foram corridos no dev. A secção 16 tem os números.
- Uma submissão tardia (AKSH, 0,5200), feita antes da publicação das etiquetas, aparece à parte em [paper/leaderboard.md](paper/leaderboard.md) e não entra nesta classificação.

## 10. Efeito das correções da auditoria (antes vs. depois)

O commit `5fd9920` só tinha resultados do dev, de 20 experiências. Esta tabela compara-os com os resultados do dev do código corrigido.
- "Afirmações melhores" e "Afirmações piores" contam as afirmações cujo RR mudou.
- O p vem do mesmo teste de permutação emparelhado por grupos que o nosso artigo usa, sem correção de Holm.

{{table:old_new}}

- **Primeira fase.** Nenhum sistema mudou mais de 0,0005 na média oficial, e cada um mudou o RR de menos de 25 afirmações, tudo dentro do ruído.
  - O erro do HTML que apagava texto tocava em poucos artigos certos (1,3% das afirmações inglesas do dev).
  - A ordem dos empates raramente decide o top 5.
- **C3:** {{old:C3:delta}}. {{old:C3:better}} afirmações melhoraram e {{old:C3:worse}} pioraram (p = {{old:C3:p}}), sobretudo por causa da nova regra de desempate do RRF.
- **C4:** {{old:C4:delta}}. As pontuações do bge-reranker raramente empatam, e poucas afirmações são longas o suficiente para a nova truncagem contar.
- **C5:** {{old:C5:delta}}, com {{old:C5:better}} afirmações melhores e {{old:C5:worse}} piores; a diferença não é significativa (p = {{old:C5:p}}).
  - É o efeito conjunto do log-odds em float32, da regra de desempate, da nova truncagem da afirmação e do artigo, e das novas listas de candidatos. Antes da correção, a meia precisão arredondava P(yes) para exatamente 1,0 em muitos candidatos.
- **Conclusão:** as conclusões anteriores à auditoria mantêm-se, e os resultados vêm agora de código corrigido e reprodutível.

## 11. Alterações ao repositório

Tudo o que se segue está na pasta de trabalho e **ainda não tem commit** (o último commit é o `5fd9920`).

### 11.1 Erros que mudaram, ou podiam ter mudado, os resultados

1. **A limpeza apagava texto verdadeiro dos resumos** ([src/preprocess.py](src/preprocess.py)).
   - Antes: o padrão `<[^>]+>` tirava tudo o que estava entre um `<` e o `>` seguinte. Uma desigualdade como `p < 0.05 … n > 100` perdia todo o texto entre os dois sinais, às vezes a maior parte de um resumo.
     - Eram 283 trechos, com 89 528 caracteres, em 168 resumos.
     - Entre esses resumos estava o artigo certo de 1,3% das afirmações inglesas do dev e de 2,4% das do teste.
   - Agora: só saem as etiquetas HTML de uma lista fechada (`i`, `sub`, `sup`, `scp`, `p`, …) e as etiquetas XML com prefixo (`jats:p`, `mml:math`), e o texto dos índices fica (`CO<sub>2</sub>` fica `CO2`).
   - Teste: `test_inequalities_are_not_tags`.
2. **As pontuações do Qwen3-Reranker saturavam** ([src/reranking.py](src/reranking.py)).
   - Antes: a pontuação era P(yes) em meia precisão, que arredonda para exatamente 1,0 em muitos candidatos, por isso a ordem entre eles era decidida pela regra de desempate.
   - Agora: log P(yes) − log P(no), calculado em precisão simples (float32).
3. **Os empates iam para o identificador de artigo mais pequeno**, que nada diz sobre a relevância.
   - Antes: tanto o RRF ([src/hybrid.py](src/hybrid.py)) como os rerankers ordenavam as pontuações iguais pelo `pubkey`.
   - Agora: os empates do RRF vão para a melhor posição no modelo denso, depois para a melhor posição no BM25 e, por fim, para o `pubkey`. Os empates dos rerankers mantêm a ordem de C3.
   - Testes: `test_equal_scores_go_to_the_dense_ranking` e `test_a_tie_keeps_the_candidate_order`.
4. **A truncagem dos rerankers podia espremer o artigo.**
   - Antes: o tokenizador truncava o par como um todo, por isso uma afirmação longa podia ocupar boa parte dos 512 tokens.
   - Agora: a afirmação fica com 256 tokens, no máximo, e o artigo com o resto.
5. **Os empates na fronteira do top k dos embeddings eram arbitrários** ([src/embeddings.py](src/embeddings.py)).
   - Antes: o `numpy.argpartition` decidia qual de vários artigos empatados entrava no top k.
   - Agora: uma ordenação exata, em que os empates vão para o `pubkey` mais pequeno.
   - Testes: `test_tie_breaks_by_smaller_pubkey` e `test_tie_at_the_boundary_keeps_the_smaller_pubkey`.
6. **A cache de embeddings podia devolver vetores desatualizados.**
   - Antes: a cache de título + resumo tinha só o nome do modelo, por isso, depois da correção da limpeza, teria devolvido sem aviso os vetores do texto antigo.
   - Agora: o nome do ficheiro da cache é um hash do modelo e do texto de todos os artigos.
7. **A cache de traduções era associada às afirmações pela posição** ([src/translation.py](src/translation.py)).
   - Antes: uma lista de traduções era associada às afirmações pela ordem. Uma corrida de verificação escreveu por cima dela, e uma afirmação alterada teria ficado com a tradução antiga.
   - Agora: a cache é indexada pelo id da afirmação e guarda o texto de partida e o modelo, por isso uma afirmação alterada volta a ser traduzida.
   - Teste: `test_cache_needs_the_same_text_and_model`.
8. **O BM25 podia devolver menos de cinco artigos** ([src/bm25.py](src/bm25.py)), o que o avaliador oficial rejeita. O top 5 é agora completado com artigos sem pontuação, que nunca entram na fusão.
   - Testes: `test_fill_completes_short_lists_with_unmatched_papers` e `test_official_scorer_rejects_a_short_list`.

### 11.2 O que faltava para terminar o projeto

9. **Split de teste.** Estava tudo fixo no dev. `python src/main.py --split test …` grava agora em `results/metrics/test/` e `results/rankings/test/`.
10. **Corridas de verificação.** `--limit N` fica com as N primeiras afirmações de cada idioma e grava em `results/*/smoke/<split>/`, para que uma verificação rápida nunca escreva por cima dos resultados verdadeiros.
11. **Profundidade 100.** Todas as fases ordenam agora 100 artigos, e cada ranking regista a posição do artigo certo entre eles (`rank_100`). O Recall@k, o teto da reordenação e as matrizes de transição precisam disso ([src/evaluate.py](src/evaluate.py)).
12. **A análise de erros** ([src/error_analysis.py](src/error_analysis.py)) era um esboço de uma linha; tem agora cerca de 1 000 linhas. Calcula:
    - os intervalos por bootstrap por grupos, os testes de permutação emparelhados e a correção de Holm
    - PI1: os quartis de sobreposição e a complementaridade
    - PI2: a deteção das pistas de metadados, os resultados com e sem cada pista, o efeito dos metadados com intervalos, e a medição da truncagem
    - PI3: o Recall@k, as matrizes de transição e as causas das falhas
    - cinco figuras por split, em PNG e PDF
    - `summary.md` e `analysis.json`
    - `examples.md`, uma amostra de falhas para anotar, que o git ignora porque cita o dataset
13. **Novas experiências de que as perguntas de investigação precisavam.**
    - B1m–B4m mantêm as @menções como palavras. Isto precisou de um novo campo `text_mentions` em [src/preprocess.py](src/preprocess.py); teste: `test_mentions`.
    - B2t–B4t juntam metadados às afirmações de C1 e C2. O bloco B só tinha usado as afirmações originais, o que diz pouco sobre o alemão e o francês.
    - C4-en e C5-en dão ao reranker uma consulta só em inglês.
14. **[src/main.py](src/main.py)**:
    - Lê e valida os argumentos e os nomes das experiências.
    - Calcula a primeira fase (C1 e C2 com profundidade 100) uma vez por split e reutiliza-a em C3–C5.
    - Uma experiência B grava os resultados do BM25 e do BGE-M3 (`-bge`).
15. **[src/evaluate.py](src/evaluate.py)** volta a avaliar ficheiros de rankings já feitos, a partir da linha de comandos.

### 11.3 Fiabilidade da corrida de 24 horas

16. **Checkpoints do reranker.** Cada bloco de 64 afirmações é acrescentado a `results/checkpoints/`, com uma impressão digital da versão da função de pontuação, da coleção, da consulta e dos candidatos.
    - Uma corrida interrompida continua onde parou, e uma terminada é lida de volta.
    - Uma linha cortada a meio por uma falha não estraga a seguinte.
    - Testes: `test_checkpoint_is_reused_only_for_the_same_input` e `test_a_checkpoint_line_cut_short_does_not_swallow_the_next_row`.
17. **Caches seguras.** As caches são escritas de forma atómica. Uma cache de embeddings cortada a meio volta a ser codificada, e uma cache de traduções cortada a meio é lida como vazia.
    - Testes: `test_a_cache_cut_short_is_encoded_again` e `test_a_cache_cut_short_is_read_as_empty`.
18. **Fuga de memória da GPU.** O sentence-transformers 6.3 mantinha na GPU todos os modelos carregados, o que tornava a codificação até cerca de 20× mais lenta. O `unload()` tira agora o modelo da placa e larga a referência.
    - Teste: `test_unload_moves_the_model_off_the_gpu_and_breaks_the_card_link`.
19. **Limite de memória da GPU.** O processo fica limitado a 80% da placa, e a cache da GPU é esvaziada depois da codificação e depois de cada bloco da reordenação.
    - Sem o limite, o driver do Windows passava memória para a RAM partilhada do sistema, através do PCIe, o que tornava o B3-bge cerca de 3× mais lento.
20. **Lotes por comprimento.** Os pares do reranker são ordenados por comprimento e agrupados por um orçamento de tokens: 16 384 tokens no bge-reranker e 8 192 no Qwen3, com 64 pares por lote, no máximo. Antes, os lotes tinham um tamanho fixo de 32 e 4 pares.
21. **[experiments/run_all.ps1](experiments/run_all.ps1)** corre todos os passos por ordem, regista-os em `results/logs/run_all.log` e para na primeira falha.
    - A ordem é: primeira fase do dev, C5 do dev, primeira fase do teste, C5 do teste, C4/C4-en/C5-en do dev, C4/C4-en/C5-en do teste e, por fim, a análise dos dois splits.
    - Mantém o Windows acordado sem mudar nenhuma definição de energia, e retoma onde parou quando é corrido de novo.
22. **[experiments/progress.ps1](experiments/progress.ps1)** é uma janela de progresso ao vivo: passos feitos, afirmações reordenadas, estado da GPU e tempo que falta.

### 11.4 Análise e figuras

23. **Figuras (6 de dezembro).**
    - Cada sistema tem sempre a mesma cor e o mesmo marcador, em todas as figuras.
    - A paleta foi verificada com um validador de deficiências da visão das cores, e as variantes só em inglês têm riscas ou marcadores vazios.
    - Os rótulos longos são partidos em linhas, as legendas já não tapam dados, os painéis do PI2 partilham o eixo y, e os pontos da figura de recall têm rótulos.
24. **Depois da corrida (7 de dezembro)**, em [src/error_analysis.py](src/error_analysis.py):
    - Os sistemas aparecem por uma ordem natural: B1 antes de B1-bge, C4 antes de C4-en.
    - As transições da reordenação são impressas como matrizes 5×5, com rótulos em português.
    - C4-en e C5-en estão na tabela de Recall@k, e o C4-en está na figura de recall como marcador vazio.
    - A legenda da figura de recall fica ao lado do gráfico, e os rótulos dos pontos têm um fundo branco, para que uma linha possa passar por trás deles.
    - Foram acrescentadas duas comparações à família PI3 (C4-en vs. C3, C5 vs. C4-en).
    - Os dois splits foram analisados de novo.
25. **Docstring.** A docstring de [src/hybrid.py](src/hybrid.py) dizia que a regra de desempate ajudava cerca de 130 afirmações. Esse número vinha de uma estimativa sobre o erro do Qwen3, por isso foi retirado.

### 11.5 Documentação, rascunhos do artigo, dependências e higiene do git

26. **[README.md](README.md)** foi reescrito e depois traduzido para português europeu:
    - a organização, a instalação e as regras dos dados
    - a tabela das experiências e os comandos
    - a corrida completa e a análise
    - as decisões que mudam os resultados
27. **[paper/dados_e_preprocessamento.md](paper/dados_e_preprocessamento.md)** foi corrigido: os passos da limpeza, as @menções, e o erro do HTML com os seus números.
28. **Novos rascunhos do artigo, em português europeu:**
    - [paper/metodologia.md](paper/metodologia.md): a metodologia, incluindo a estatística e as famílias de Holm.
    - [paper/leaderboard.md](paper/leaderboard.md): o leaderboard oficial e a posição que os nossos sistemas teriam.
    - [paper/apresentacao.md](paper/apresentacao.md): um esboço de 12 diapositivos, cujas mensagens já dizem as conclusões.
29. **[requirements.txt](requirements.txt)**:
    - Saiu o `datasets`, que não era usado.
    - Entraram `numpy`, `scipy`, `matplotlib`, `sacremoses` (de que o tokenizador do MarianMT precisa) e `transformers>=4.56`.
    - Ficaram registadas as versões usadas: torch 2.14.1+cu130, transformers 5.26.0 e sentence-transformers 6.3.0.
30. **[.gitignore](.gitignore)** ignora agora:
    - `results/embeddings/`, `results/checkpoints/` e `results/logs/`
    - os resultados das corridas de verificação
    - `results/analysis/*/examples.md`
31. **Caches de embeddings.** As seis caches antigas em `results/embeddings/` saíram do git. Continuam no histórico dos commits anteriores.
32. **Testes.** Há 40 testes unitários, e passam todos (`python -m unittest discover -s tests`):

{{table:tests}}

Desde o `5fd9920` mudaram {{gitstat:files}} ficheiros que já existiam nesse commit, com {{gitstat:insertions}} linhas acrescentadas e {{gitstat:deletions}} retiradas; só o `src/error_analysis.py` conta {{numstat:src/error_analysis.py}} das linhas acrescentadas. Os resultados, as caches e os ficheiros novos não entram nesta conta.
- **Ficheiros novos:**
  - `RESULTS.md` (este ficheiro), com ligação a partir do README, e o gerador que o escreve: `experiments/build_results_md.py` e `experiments/RESULTS.template.md`
  - `experiments/run_all.ps1` e `experiments/progress.ps1`
  - `paper/metodologia.md`, `paper/leaderboard.md` e `paper/apresentacao.md`
  - `tests/test_bm25.py` e `tests/test_error_analysis.py`
  - `results/analysis/<split>/summary.md` e `analysis.json`
  - `results/figures/<split>/*`
  - as novas métricas e os novos rankings: B1m–B4m, B2t–B4t, C4-en, C5-en e tudo o que está em `test/`
- **Apagar antes do commit:** uma cache do PowerShell de 8 KB, `Microsoft/Windows/PowerShell/ModuleAnalysisCache`, foi parar por engano à pasta do repositório.

## 12. A corrida completa

O `experiments/run_all.ps1` foi lançado no domingo, 6 de dezembro. Foi relançado três vezes nessa tarde, de cada vez para incluir uma correção:

{{table:restarts}}

Depois do último relançamento, correu sem falhas. Demorou **{{runtime:all}}** no total, quase todo esse tempo na reordenação:

{{table:timeline}}

Velocidade da reordenação:

{{table:throughput}}

- **Ambiente:** NVIDIA RTX 2060 com 6 GB, Windows 11, Python 3.13, PyTorch 2.14.1 (CUDA 13.0), transformers 5.26.0 e sentence-transformers 6.3.0.
- **Temperatura da GPU.** A placa trabalhou a 84–87 °C, com as ventoinhas perto dos 94%, e a redução térmica do driver esteve às vezes ativa. Isso só tornou a corrida mais lenta.
- **Nova análise.** Depois da corrida, a análise dos dois splits foi feita de novo com as alterações do ponto 24 da secção 11. As pontuações e os rankings não foram tocados.

## 13. Figuras

Cada figura está em `results/figures/dev/` e em `results/figures/test/`, em PNG (300 dpi) e PDF. Os rótulos estão em português, para o nosso artigo.

| Ficheiro | O que mostra |
|---|---|
| `bloco_a_mrr_por_lingua` | MRR@5 por idioma de A1–A7, com uma linha para a média dos idiomas |
| `pi1_sobreposicao_lexical` | MRR@5 por quartil de sobreposição lexical, um painel por idioma, para A5, A7 e C5 |
| `pi2_metadados_delta` | Variação do MRR@5 com cada campo de metadados e com as @menções mantidas, com intervalos a 95%, para o BM25 e o BGE-M3 |
| `pi3_recall_por_profundidade` | Recall@k de C1, C2 e C3 para k = 1–100, com C4, C4-en e C5 em k = 5 |
| `pi3_reordenacao_por_lingua` | MRR@5 por idioma de C3, C4, C4-en, C5 e C5-en |

## 14. Ressalvas e limitações

- **Zero-shot.** Nenhum modelo foi afinado (fine-tuning), e o split train nunca foi usado.
- **Experiências acrescentadas depois de ver resultados.**
  - C4-en e C5-en foram acrescentadas depois de o C4 falhar no dev, por isso os seus números no dev são exploratórios. A corrida no teste, feita sem mudar nenhuma escolha, confirma-os.
  - Duas comparações do PI3 foram acrescentadas à família depois de vistos os resultados.
- **A posição no leaderboard** é indicativa: foi calculada depois da campanha, com as etiquetas publicadas, e nada foi submetido.
- **Truncagem.**
  - O BGE-M3 e os rerankers leem 512 tokens, no máximo. Cerca de 20% dos textos título + resumo são mais longos do que isso.
  - O Qwen3 gasta 73 desses tokens com a instrução e o formato de conversa.
  - O BGE-M3 nunca lê os autores de 20% dos artigos do B2 nem a revista de 58,5% dos artigos do B4.
- **Os metadados** só entram na primeira fase, nunca no reranker.
- **A qualidade da tradução** não foi medida. No alemão e no francês, a sobreposição lexical é medida sobre a tradução automática.
- **Os detetores de pistas são heurísticas.** As contagens de afirmações que nomeiam uma revista ou um autor são estimativas.
- **A comparação antes/depois** é só no dev, porque o último commit não tinha resultados do teste.
- **Estatística.**
  - O método de Holm corrige dentro de cada família, não entre famílias, e os intervalos não são ajustados para comparações múltiplas.
  - Alguns efeitos são significativos no teste mas não no dev, porque o teste tem mais afirmações. A direção é a mesma nos dois splits.

## 15. O que falta

À data de 7 de dezembro; o artigo é entregue a 12 de dezembro e a apresentação é a 14 de dezembro.

1. **O nosso artigo (em português europeu).**
   - Já há rascunhos da metodologia e dos dados e pré-processamento.
   - Falta escrever a introdução, o trabalho relacionado, os resultados, a discussão e a conclusão.
2. **Anotação das falhas.** Ler cerca de 40 falhas em `results/analysis/<split>/examples.md` e agrupá-las em categorias, para a discussão e para o diapositivo 11. O ficheiro fica só no computador local.
3. **Diapositivos**, a partir de [paper/apresentacao.md](paper/apresentacao.md).
4. **Commit.** Primeiro apagar a pasta `Microsoft/` que ficou perdida no repositório, depois fazer commit de tudo o que está acima.

## 16. Variantes seguintes (dezembro de 2026)

Corridas depois de C1–C5, sobre os mesmos 100 candidatos da fusão C3. Nenhuma foi afinada. Os intervalos de confiança e os testes de permutação desta secção não foram calculados: os números vêm de `results/metrics/`.

O C6, o C7 e o C8 ficaram só no desenvolvimento. O reranker de 4B levou cerca de 9 horas nas 4 993 afirmações do dev; no teste, com 8 172, seriam cerca de 17 horas e meia. O C7 e o C8, a 1024 tokens, levam cerca de 6 horas cada um no teste. Não houve tempo de GPU para os três. O C9, que no dev foi o melhor dos modelos de 0,6B, foi o único repetido no teste. Os pesos do C9 foram escolhidos no dev e aplicados no teste sem nova procura.

A referência no dev é o C5, 0,5932. No teste, o C5 tem 0,5766.

| ID | O que muda | Split | EN | DE | FR | Média | Δ face ao C5 |
|---|---|---|---:|---:|---:|---:|---:|
| C7 | Qwen3-0.6B, contexto de 1024 tokens, título + resumo | dev | 0,6248 | 0,5088 | 0,6597 | 0,5978 | +0,0046 |
| C8 | C7, com revista e nomes dos autores antes do resumo | dev | 0,6445 | 0,5260 | 0,6676 | 0,6127 | +0,0195 |
| C9 | soma ponderada de BM25, BGE-M3 e Qwen3-0.6B (0,1 / 0,1 / 0,8) | dev | 0,6441 | 0,5232 | 0,6787 | 0,6153 | +0,0222 |
| C6 | Qwen3-Reranker-4B, 512 tokens, título + resumo | dev | 0,6692 | 0,5922 | 0,7140 | 0,6585 | +0,0653 |
| C9 | os mesmos pesos | teste | 0,6203 | 0,5674 | 0,6268 | 0,6048 | +0,0283 |

- **C7.** Alargar o contexto de 512 para 1024 tokens acrescenta 0,0046 no dev. O Recall@5 médio passa de 0,6962 para 0,7035 e o nDCG@5 de 0,6191 para 0,6244. O ganho existe nos três idiomas e é pequeno.
- **C8.** A revista e os nomes dos autores ficam antes do resumo, com rótulo. As afiliações saem. No dev sobe 0,0149 face ao C7 e 0,0195 face ao C5. O inglês sobe 0,0196, o alemão 0,0172 e o francês 0,0079. O Recall@5 médio é 0,7077 e o nDCG@5 médio é 0,6366. O modelo corta o fim do texto, por isso estes campos, escritos no início, não saem fora nos artigos longos.
- **C9.** As pontuações do BM25 (C1), do BGE-M3 (C2) e do Qwen3-0.6B a 512 tokens são normalizadas de 0 a 1 dentro dos 100 candidatos de cada afirmação e somadas com pesos fixos. A grelha de 0,1 no dev escolheu 0,1 / 0,1 / 0,8. Sozinho, dentro desses candidatos, o Qwen3 tem 0,5930, o BGE-M3 0,4871 e o BM25 0,4479. A soma chega a 0,6153 no dev (Recall@5 0,7069, nDCG@5 0,6384). O peso foi escolhido no mesmo split. No teste, sem nova procura, a média é 0,6048: +0,0282 em inglês, +0,0325 em alemão e +0,0241 em francês. O Recall@5 médio é 0,7013 e o nDCG@5 médio é 0,6290. Ficaria em 13.º entre 37 equipas, entre varytrieval (0,6388) e FELLA (0,5961). A posição é indicativa: não houve submissão.
- **C6.** O mesmo candidato e o mesmo texto do C5, com o `Qwen/Qwen3-Reranker-4B`. No dev é o melhor resultado: 0,6585, mais 0,0653 do que o C5 e mais 0,0431 do que o C9. O Recall@5 médio é 0,7445 e o nDCG@5 médio é 0,6801. O teste não foi corrido.

O BM25 e o BGE-M3 do C9 são o C1 e o C2: afirmação traduzida no BM25, afirmação original seguida da tradução no BGE-M3, título e resumo nos dois. A revista no BM25 e os autores no BGE-M3 tinham ganhos abaixo de 0,01 e não entram.

---

## Apêndice A — MRR@5 oficial por idioma, com intervalos a 95%

Teste:

{{table:ci_test}}

Dev:

{{table:ci_dev}}

## Apêndice B — Recall@5 e nDCG@5 por idioma

Teste:

{{table:recall_detail_test}}

Dev:

{{table:recall_detail_dev}}

## Apêndice C — Recall@k por idioma

Teste:

{{table:recall_by_language_test}}

Dev:

{{table:recall_by_language_dev}}

## Apêndice D — Para onde a reordenação leva o artigo certo

As linhas dão a posição do artigo certo em C3; as colunas, a posição depois da reordenação. A classe ">100" quer dizer que o artigo certo não está entre os candidatos, por isso fica lá.

Teste:

{{table:transitions_test}}

Dev:

{{table:transitions_dev}}

## Apêndice E — Afirmações com e sem uma pista de metadados

MRR@5 de cada sistema nas afirmações que têm a pista e nas que não a têm. As colunas "todos" juntam os idiomas, por isso refletem sobretudo o inglês.

Teste:

{{table:cue_subsets_test}}

Dev:

{{table:cue_subsets_dev}}
