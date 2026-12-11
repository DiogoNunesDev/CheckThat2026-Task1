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

- **Sistema final: C5.** O BM25 pesquisa com a afirmação traduzida para inglês, e o BGE-M3 com a afirmação original seguida da tradução. O RRF funde os 100 primeiros de cada um, e o Qwen3-Reranker-0.6B reordena esses 100 candidatos. O C5 foi escolhido no dev, onde tem **0,5932**, o melhor resultado de C1–C5. As variantes C6–C9, corridas depois, estão na secção 16. O C6 é mais alto no dev, mas esse modelo não foi corrido no teste.
- **Teste: 0,5766** de MRR@5 oficial, com intervalo de confiança a 95% [0,557; 0,597]: EN 0,5921, DE 0,5349, FR 0,6027.
  - Ficaria na **16.ª posição entre 37** equipas, entre BoPC e Cobalt. A comparação é só indicativa, porque avaliámos depois de publicadas as etiquetas do teste e nunca submetemos.
- **O que explica o resultado** (teste, média oficial; todas as diferenças abaixo são significativas depois da correção de Holm, exceto quando se indica o p):
  - A recuperação densa multilingue é melhor do que o BM25 sobre as afirmações originais (BGE-M3: +0,1720). Traduzir as afirmações recupera a maior parte do que o BM25 perde em alemão e francês (+0,1570).
  - Fundir o BM25 e o BGE-M3 é melhor do que cada um deles: +0,0564 sobre o BM25 e +0,0315 sobre o BGE-M3.
  - Reordenar com o Qwen3 acrescenta +0,0763 à fusão.
  - Com a consulta bilingue, o bge-reranker-v2-m3 é *pior* do que não reordenar (C4 − C3 = −0,0738). A perda está toda no alemão e no francês. Com uma consulta só em inglês ganha +0,0457: o que o prejudicava era misturar dois idiomas na mesma consulta.
  - O idioma da consulta não afeta o Qwen3: C5-en − C5 = +0,0021, p = 0,5603.
  - Os metadados mudam os resultados em cerca de 0,02, no máximo. Os autores prejudicam o BM25 (−0,0201) e ajudam um pouco o BGE-M3 (+0,0097); a revista ajuda um pouco o BM25 (+0,0050). Só 703 de 8 172 (8,6%) afirmações do teste nomeiam a revista do artigo certo, e 689 de 8 172 (8,4%) nomeiam um dos seus autores ou uma das suas instituições.
- **As correções da auditoria quase não mudaram os resultados no dev.**
  - Primeira fase: ±0,0005, no máximo.
  - C3: +0,0011.
  - C5: +0,0024 (p = 0,1036).

  As correções importam porque os resultados vêm agora de código sem erros conhecidos, não porque tenham mudado as conclusões.

## 2. Tarefa, dados e avaliação

Cada afirmação de uma rede social está em inglês, alemão ou francês. O sistema tem de encontrar o único artigo científico a que a afirmação se refere, numa coleção comum de 10 000 artigos em inglês. Cada artigo tem título, resumo, autores com afiliações e revista.

Afirmações avaliadas:

| Split | EN | DE | FR | Total |
|---|---:|---:|---:|---:|
| dev | 3 905 | 386 | 702 | 4 993 |
| teste | 6 076 | 876 | 1 220 | 8 172 |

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

| ID | Sistema | EN | DE | FR | **Média (oficial)** | IC 95% da média | R@5 | nDCG@5 |
|---|---|---:|---:|---:|---:|---|---:|---:|
| A1 | BM25, afirmação original | 0,5086 | 0,1471 | 0,2050 | **0,2869** | [0,273; 0,300] | 0,3465 | 0,3018 |
| A2 | mE5-base, afirmação original | 0,4769 | 0,3349 | 0,4106 | **0,4074** | [0,389; 0,426] | 0,5146 | 0,4342 |
| A3 | mE5-large, afirmação original | 0,5049 | 0,3927 | 0,4611 | **0,4529** | [0,434; 0,472] | 0,5590 | 0,4794 |
| A4 | BGE-M3, afirmação original | 0,4902 | 0,4092 | 0,4772 | **0,4589** | [0,440; 0,479] | 0,5592 | 0,4840 |
| A5 | BM25, afirmação traduzida para inglês | 0,5086 | 0,3529 | 0,4701 | **0,4439** | [0,427; 0,462] | 0,5322 | 0,4660 |
| A6 | BGE-M3, afirmação traduzida para inglês | 0,4902 | 0,4191 | 0,4945 | **0,4679** | [0,448; 0,488] | 0,5659 | 0,4924 |
| A7 | BGE-M3, original + tradução | 0,4902 | 0,4258 | 0,4904 | **0,4688** | [0,449; 0,489] | 0,5668 | 0,4933 |
| B1 | BM25, título + resumo (o mesmo que A1) | 0,5086 | 0,1471 | 0,2050 | **0,2869** | [0,273; 0,300] | 0,3465 | 0,3018 |
| B1-bge | BGE-M3, título + resumo (o mesmo que A4) | 0,4902 | 0,4092 | 0,4772 | **0,4589** | [0,440; 0,479] | 0,5592 | 0,4840 |
| B1m | BM25, título + resumo, @menções mantidas | 0,5092 | 0,1462 | 0,2060 | **0,2871** | [0,273; 0,301] | 0,3472 | 0,3021 |
| B1m-bge | BGE-M3, título + resumo, @menções mantidas | 0,4897 | 0,4107 | 0,4783 | **0,4596** | [0,441; 0,480] | 0,5601 | 0,4847 |
| B2 | BM25, + autores | 0,4682 | 0,1493 | 0,1828 | **0,2668** | [0,254; 0,281] | 0,3266 | 0,2817 |
| B2-bge | BGE-M3, + autores | 0,4958 | 0,4191 | 0,4910 | **0,4686** | [0,449; 0,488] | 0,5778 | 0,4959 |
| B2m | BM25, + autores, @menções mantidas | 0,4718 | 0,1510 | 0,1849 | **0,2692** | [0,256; 0,283] | 0,3302 | 0,2845 |
| B2m-bge | BGE-M3, + autores, @menções mantidas | 0,4960 | 0,4225 | 0,4915 | **0,4700** | [0,451; 0,489] | 0,5802 | 0,4975 |
| B2t | BM25 com as afirmações de C1, + autores | 0,4682 | 0,3467 | 0,4728 | **0,4292** | [0,412; 0,447] | 0,5096 | 0,4493 |
| B2t-bge | BGE-M3 com as afirmações de C2, + autores | 0,4958 | 0,4388 | 0,5055 | **0,4800** | [0,460; 0,499] | 0,5821 | 0,5056 |
| B3 | BM25, + revista | 0,5152 | 0,1498 | 0,2107 | **0,2919** | [0,278; 0,306] | 0,3515 | 0,3068 |
| B3-bge | BGE-M3, + revista | 0,4922 | 0,4090 | 0,4820 | **0,4610** | [0,442; 0,481] | 0,5634 | 0,4866 |
| B3m | BM25, + revista, @menções mantidas | 0,5184 | 0,1501 | 0,2128 | **0,2938** | [0,280; 0,308] | 0,3538 | 0,3088 |
| B3m-bge | BGE-M3, + revista, @menções mantidas | 0,4923 | 0,4114 | 0,4837 | **0,4625** | [0,444; 0,483] | 0,5634 | 0,4877 |
| B3t | BM25 com as afirmações de C1, + revista | 0,5152 | 0,3584 | 0,4780 | **0,4505** | [0,433; 0,469] | 0,5372 | 0,4722 |
| B3t-bge | BGE-M3 com as afirmações de C2, + revista | 0,4922 | 0,4299 | 0,4921 | **0,4714** | [0,452; 0,492] | 0,5721 | 0,4965 |
| B4 | BM25, + autores + revista | 0,4754 | 0,1493 | 0,1876 | **0,2708** | [0,258; 0,285] | 0,3319 | 0,2860 |
| B4-bge | BGE-M3, + autores + revista | 0,4961 | 0,4199 | 0,4908 | **0,4689** | [0,450; 0,489] | 0,5786 | 0,4964 |
| B4m | BM25, + autores + revista, @menções mantidas | 0,4812 | 0,1525 | 0,1905 | **0,2747** | [0,262; 0,289] | 0,3362 | 0,2901 |
| B4m-bge | BGE-M3, + autores + revista, @menções mantidas | 0,4962 | 0,4234 | 0,4919 | **0,4705** | [0,451; 0,490] | 0,5804 | 0,4980 |
| B4t | BM25 com as afirmações de C1, + autores + revista | 0,4754 | 0,3491 | 0,4766 | **0,4337** | [0,416; 0,452] | 0,5145 | 0,4539 |
| B4t-bge | BGE-M3 com as afirmações de C2, + autores + revista | 0,4961 | 0,4378 | 0,5052 | **0,4797** | [0,460; 0,499] | 0,5800 | 0,5048 |
| C1 | BM25, afirmação traduzida (o mesmo que A5) | 0,5086 | 0,3529 | 0,4701 | **0,4439** | [0,427; 0,462] | 0,5322 | 0,4660 |
| C2 | BGE-M3, original + tradução (o mesmo que A7) | 0,4902 | 0,4258 | 0,4904 | **0,4688** | [0,449; 0,489] | 0,5668 | 0,4933 |
| C3 | RRF de C1 e C2 | 0,5448 | 0,4388 | 0,5173 | **0,5003** | [0,482; 0,520] | 0,6003 | 0,5254 |
| C4 | C3 + bge-reranker-v2-m3, consulta bilingue | 0,5575 | 0,3265 | 0,3956 | **0,4265** | [0,408; 0,445] | 0,5505 | 0,4574 |
| C4-en | C3 + bge-reranker-v2-m3, consulta em inglês | 0,5575 | 0,5024 | 0,5780 | **0,5460** | [0,526; 0,568] | 0,6443 | 0,5706 |
| C5 | C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,5921 | 0,5349 | 0,6027 | **0,5766** | [0,557; 0,597] | 0,6870 | 0,6042 |
| C5-en | C3 + Qwen3-Reranker-0.6B, consulta em inglês | 0,5921 | 0,5411 | 0,6030 | **0,5787** | [0,559; 0,599] | 0,6846 | 0,6053 |

### 4.2 Dev

| ID | Sistema | EN | DE | FR | **Média (oficial)** | IC 95% da média | R@5 | nDCG@5 |
|---|---|---:|---:|---:|---:|---|---:|---:|
| A1 | BM25, afirmação original | 0,5124 | 0,1557 | 0,2097 | **0,2926** | [0,274; 0,312] | 0,3517 | 0,3074 |
| A2 | mE5-base, afirmação original | 0,4909 | 0,3301 | 0,4445 | **0,4219** | [0,396; 0,448] | 0,5139 | 0,4448 |
| A3 | mE5-large, afirmação original | 0,5104 | 0,3910 | 0,4748 | **0,4587** | [0,433; 0,485] | 0,5597 | 0,4840 |
| A4 | BGE-M3, afirmação original | 0,5099 | 0,3974 | 0,5181 | **0,4751** | [0,450; 0,503] | 0,5676 | 0,4982 |
| A5 | BM25, afirmação traduzida para inglês | 0,5124 | 0,3437 | 0,4860 | **0,4473** | [0,425; 0,471] | 0,5304 | 0,4682 |
| A6 | BGE-M3, afirmação traduzida para inglês | 0,5099 | 0,4118 | 0,5340 | **0,4852** | [0,461; 0,513] | 0,5769 | 0,5081 |
| A7 | BGE-M3, original + tradução | 0,5099 | 0,4204 | 0,5303 | **0,4869** | [0,461; 0,514] | 0,5767 | 0,5094 |
| B1 | BM25, título + resumo (o mesmo que A1) | 0,5124 | 0,1557 | 0,2097 | **0,2926** | [0,274; 0,312] | 0,3517 | 0,3074 |
| B1-bge | BGE-M3, título + resumo (o mesmo que A4) | 0,5099 | 0,3974 | 0,5181 | **0,4751** | [0,450; 0,503] | 0,5676 | 0,4982 |
| B1m | BM25, título + resumo, @menções mantidas | 0,5114 | 0,1557 | 0,2090 | **0,2920** | [0,273; 0,311] | 0,3519 | 0,3070 |
| B1m-bge | BGE-M3, título + resumo, @menções mantidas | 0,5071 | 0,3920 | 0,5165 | **0,4719** | [0,447; 0,499] | 0,5660 | 0,4954 |
| B2 | BM25, + autores | 0,4779 | 0,1584 | 0,2106 | **0,2823** | [0,264; 0,302] | 0,3427 | 0,2974 |
| B2-bge | BGE-M3, + autores | 0,5138 | 0,4045 | 0,5159 | **0,4781** | [0,452; 0,505] | 0,5731 | 0,5019 |
| B2m | BM25, + autores, @menções mantidas | 0,4803 | 0,1592 | 0,2114 | **0,2836** | [0,265; 0,303] | 0,3444 | 0,2988 |
| B2m-bge | BGE-M3, + autores, @menções mantidas | 0,5121 | 0,3999 | 0,5168 | **0,4763** | [0,451; 0,504] | 0,5741 | 0,5008 |
| B2t | BM25 com as afirmações de C1, + autores | 0,4779 | 0,3295 | 0,4822 | **0,4299** | [0,408; 0,453] | 0,5111 | 0,4504 |
| B2t-bge | BGE-M3 com as afirmações de C2, + autores | 0,5138 | 0,4206 | 0,5383 | **0,4909** | [0,465; 0,517] | 0,5848 | 0,5145 |
| B3 | BM25, + revista | 0,5209 | 0,1583 | 0,2141 | **0,2978** | [0,279; 0,317] | 0,3566 | 0,3125 |
| B3-bge | BGE-M3, + revista | 0,5089 | 0,4009 | 0,5128 | **0,4742** | [0,449; 0,502] | 0,5689 | 0,4979 |
| B3m | BM25, + revista, @menções mantidas | 0,5247 | 0,1583 | 0,2143 | **0,2991** | [0,280; 0,319] | 0,3593 | 0,3142 |
| B3m-bge | BGE-M3, + revista, @menções mantidas | 0,5085 | 0,3961 | 0,5136 | **0,4727** | [0,447; 0,500] | 0,5664 | 0,4962 |
| B3t | BM25 com as afirmações de C1, + revista | 0,5209 | 0,3502 | 0,4972 | **0,4561** | [0,434; 0,479] | 0,5366 | 0,4763 |
| B3t-bge | BGE-M3 com as afirmações de C2, + revista | 0,5089 | 0,4186 | 0,5344 | **0,4873** | [0,462; 0,514] | 0,5764 | 0,5097 |
| B4 | BM25, + autores + revista | 0,4850 | 0,1623 | 0,2146 | **0,2873** | [0,269; 0,306] | 0,3481 | 0,3025 |
| B4-bge | BGE-M3, + autores + revista | 0,5133 | 0,4065 | 0,5165 | **0,4788** | [0,453; 0,506] | 0,5733 | 0,5025 |
| B4m | BM25, + autores + revista, @menções mantidas | 0,4905 | 0,1632 | 0,2157 | **0,2898** | [0,271; 0,309] | 0,3512 | 0,3052 |
| B4m-bge | BGE-M3, + autores + revista, @menções mantidas | 0,5122 | 0,4005 | 0,5184 | **0,4770** | [0,451; 0,505] | 0,5740 | 0,5013 |
| B4t | BM25 com as afirmações de C1, + autores + revista | 0,4850 | 0,3366 | 0,4898 | **0,4372** | [0,415; 0,461] | 0,5173 | 0,4574 |
| B4t-bge | BGE-M3 com as afirmações de C2, + autores + revista | 0,5133 | 0,4189 | 0,5410 | **0,4911** | [0,466; 0,518] | 0,5870 | 0,5152 |
| C1 | BM25, afirmação traduzida (o mesmo que A5) | 0,5124 | 0,3437 | 0,4860 | **0,4473** | [0,425; 0,471] | 0,5304 | 0,4682 |
| C2 | BGE-M3, original + tradução (o mesmo que A7) | 0,5099 | 0,4204 | 0,5303 | **0,4869** | [0,461; 0,514] | 0,5767 | 0,5094 |
| C3 | RRF de C1 e C2 | 0,5515 | 0,4053 | 0,5581 | **0,5050** | [0,481; 0,529] | 0,6035 | 0,5296 |
| C4 | C3 + bge-reranker-v2-m3, consulta bilingue | 0,5597 | 0,2984 | 0,3830 | **0,4137** | [0,391; 0,437] | 0,5411 | 0,4455 |
| C4-en | C3 + bge-reranker-v2-m3, consulta em inglês | 0,5597 | 0,4696 | 0,5936 | **0,5410** | [0,516; 0,569] | 0,6320 | 0,5638 |
| C5 | C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,6165 | 0,5051 | 0,6579 | **0,5932** | [0,567; 0,621] | 0,6962 | 0,6191 |
| C5-en | C3 + Qwen3-Reranker-0.6B, consulta em inglês | 0,6165 | 0,5081 | 0,6367 | **0,5871** | [0,561; 0,615] | 0,6871 | 0,6123 |

### 4.3 Dev vs. teste

| ID | Sistema | Dev | Teste | Teste − dev |
|---|---|---:|---:|---:|
| A1 | BM25, afirmação original | 0,2926 | 0,2869 | −0,0057 |
| A2 | mE5-base, afirmação original | 0,4219 | 0,4074 | −0,0144 |
| A3 | mE5-large, afirmação original | 0,4587 | 0,4529 | −0,0058 |
| A4 | BGE-M3, afirmação original | 0,4751 | 0,4589 | −0,0162 |
| A5 | BM25, afirmação traduzida para inglês | 0,4473 | 0,4439 | −0,0035 |
| A6 | BGE-M3, afirmação traduzida para inglês | 0,4852 | 0,4679 | −0,0173 |
| A7 | BGE-M3, original + tradução | 0,4869 | 0,4688 | −0,0181 |
| B1 | BM25, título + resumo (o mesmo que A1) | 0,2926 | 0,2869 | −0,0057 |
| B1-bge | BGE-M3, título + resumo (o mesmo que A4) | 0,4751 | 0,4589 | −0,0162 |
| B1m | BM25, título + resumo, @menções mantidas | 0,2920 | 0,2871 | −0,0049 |
| B1m-bge | BGE-M3, título + resumo, @menções mantidas | 0,4719 | 0,4596 | −0,0123 |
| B2 | BM25, + autores | 0,2823 | 0,2668 | −0,0155 |
| B2-bge | BGE-M3, + autores | 0,4781 | 0,4686 | −0,0095 |
| B2m | BM25, + autores, @menções mantidas | 0,2836 | 0,2692 | −0,0144 |
| B2m-bge | BGE-M3, + autores, @menções mantidas | 0,4763 | 0,4700 | −0,0063 |
| B2t | BM25 com as afirmações de C1, + autores | 0,4299 | 0,4292 | −0,0007 |
| B2t-bge | BGE-M3 com as afirmações de C2, + autores | 0,4909 | 0,4800 | −0,0109 |
| B3 | BM25, + revista | 0,2978 | 0,2919 | −0,0059 |
| B3-bge | BGE-M3, + revista | 0,4742 | 0,4610 | −0,0132 |
| B3m | BM25, + revista, @menções mantidas | 0,2991 | 0,2938 | −0,0053 |
| B3m-bge | BGE-M3, + revista, @menções mantidas | 0,4727 | 0,4625 | −0,0103 |
| B3t | BM25 com as afirmações de C1, + revista | 0,4561 | 0,4505 | −0,0056 |
| B3t-bge | BGE-M3 com as afirmações de C2, + revista | 0,4873 | 0,4714 | −0,0159 |
| B4 | BM25, + autores + revista | 0,2873 | 0,2708 | −0,0166 |
| B4-bge | BGE-M3, + autores + revista | 0,4788 | 0,4689 | −0,0099 |
| B4m | BM25, + autores + revista, @menções mantidas | 0,2898 | 0,2747 | −0,0151 |
| B4m-bge | BGE-M3, + autores + revista, @menções mantidas | 0,4770 | 0,4705 | −0,0066 |
| B4t | BM25 com as afirmações de C1, + autores + revista | 0,4372 | 0,4337 | −0,0035 |
| B4t-bge | BGE-M3 com as afirmações de C2, + autores + revista | 0,4911 | 0,4797 | −0,0114 |
| C1 | BM25, afirmação traduzida (o mesmo que A5) | 0,4473 | 0,4439 | −0,0035 |
| C2 | BGE-M3, original + tradução (o mesmo que A7) | 0,4869 | 0,4688 | −0,0181 |
| C3 | RRF de C1 e C2 | 0,5050 | 0,5003 | −0,0047 |
| C4 | C3 + bge-reranker-v2-m3, consulta bilingue | 0,4137 | 0,4265 | +0,0128 |
| C4-en | C3 + bge-reranker-v2-m3, consulta em inglês | 0,5410 | 0,5460 | +0,0050 |
| C5 | C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,5932 | 0,5766 | −0,0166 |
| C5-en | C3 + Qwen3-Reranker-0.6B, consulta em inglês | 0,5871 | 0,5787 | −0,0084 |

- Todos os sistemas da primeira fase têm um resultado um pouco mais baixo no teste do que no dev: entre 0,001 e 0,018 a menos.
- A ordem dos sistemas principais é a mesma nos dois splits: A1 < C4 < C1 < C2 < C3 < C4-en < C5 e C5-en. A única troca é entre C5 e C5-en, cuja diferença não é significativa em nenhum dos splits.
- A reordenação muda o resultado um pouco menos no teste do que no dev:
  - C5 − C3 é +0,0763 no teste e +0,0882 no dev.
  - A perda do C4 face a C3 é −0,0738 no teste e −0,0913 no dev.

## 5. Testes de significância

Δ é o primeiro sistema menos o segundo, na média oficial. O p é bilateral, e o p (Holm) é corrigido dentro da família; a **negrito**, os p (Holm) abaixo de 0,05. Com 10 000 permutações o menor p é 0,0001, que o método de Holm multiplica pelo tamanho da família: daí os muitos valores entre 0,0006 e 0,0010.

### 5.1 PI1: modelos e representações da afirmação (10 comparações)

| Comparação | O que testa | Δ dev | p dev | p dev (Holm) | Δ teste | p teste | p teste (Holm) |
|---|---|---:|---:|---:|---:|---:|---:|
| A2 vs. A1 | mE5-base vs. BM25 (afirmações originais) | +0,1293 | 0,0001 | **0,0010** | +0,1206 | 0,0001 | **0,0010** |
| A3 vs. A1 | mE5-large vs. BM25 | +0,1661 | 0,0001 | **0,0010** | +0,1660 | 0,0001 | **0,0010** |
| A4 vs. A1 | BGE-M3 vs. BM25 | +0,1825 | 0,0001 | **0,0010** | +0,1720 | 0,0001 | **0,0010** |
| A3 vs. A2 | mE5-large vs. mE5-base | +0,0368 | 0,0001 | **0,0010** | +0,0454 | 0,0001 | **0,0010** |
| A4 vs. A3 | BGE-M3 vs. mE5-large | +0,0164 | 0,0798 | 0,1596 | +0,0060 | 0,4021 | 0,8041 |
| A5 vs. A1 | BM25: afirmação traduzida vs. original | +0,1547 | 0,0001 | **0,0010** | +0,1570 | 0,0001 | **0,0010** |
| A6 vs. A4 | BGE-M3: afirmação traduzida vs. original | +0,0101 | 0,0189 | 0,0567 | +0,0091 | 0,0014 | **0,0056** |
| A7 vs. A4 | BGE-M3: original + tradução vs. original | +0,0118 | 0,0020 | **0,0080** | +0,0099 | 0,0001 | **0,0010** |
| A7 vs. A6 | BGE-M3: original + tradução vs. tradução | +0,0017 | 0,6367 | 0,6367 | +0,0009 | 0,7296 | 0,8041 |
| A7 vs. A5 | melhor denso (A7) vs. melhor BM25 (A5) | +0,0395 | 0,0002 | **0,0010** | +0,0249 | 0,0017 | **0,0056** |

### 5.2 PI2: campos de metadados, afirmações originais (6 comparações)

| Comparação | O que testa | Δ dev | p dev | p dev (Holm) | Δ teste | p teste | p teste (Holm) |
|---|---|---:|---:|---:|---:|---:|---:|
| B2 vs. B1 | BM25: + autores | −0,0103 | 0,0219 | 0,1095 | −0,0201 | 0,0001 | **0,0006** |
| B3 vs. B1 | BM25: + revista | +0,0052 | 0,0001 | **0,0006** | +0,0050 | 0,0001 | **0,0006** |
| B4 vs. B1 | BM25: + autores + revista | −0,0053 | 0,2563 | 1,0000 | −0,0161 | 0,0001 | **0,0006** |
| B2-bge vs. B1-bge | BGE-M3: + autores | +0,0029 | 0,4636 | 1,0000 | +0,0097 | 0,0001 | **0,0006** |
| B3-bge vs. B1-bge | BGE-M3: + revista | −0,0009 | 0,6644 | 1,0000 | +0,0021 | 0,1374 | 0,1374 |
| B4-bge vs. B1-bge | BGE-M3: + autores + revista | +0,0036 | 0,3591 | 1,0000 | +0,0100 | 0,0001 | **0,0006** |

### 5.3 PI2: @menções mantidas como palavras (8 comparações)

| Comparação | O que testa | Δ dev | p dev | p dev (Holm) | Δ teste | p teste | p teste (Holm) |
|---|---|---:|---:|---:|---:|---:|---:|
| B1m vs. B1 | BM25, título + resumo: @menções mantidas | −0,0006 | 0,1511 | 0,5007 | +0,0002 | 0,5781 | 0,9129 |
| B2m vs. B2 | BM25, + autores: @menções mantidas | +0,0013 | 0,0652 | 0,3260 | +0,0025 | 0,0001 | **0,0008** |
| B3m vs. B3 | BM25, + revista: @menções mantidas | +0,0013 | 0,0079 | 0,0553 | +0,0019 | 0,0003 | **0,0018** |
| B4m vs. B4 | BM25, + autores + revista: @menções mantidas | +0,0025 | 0,0001 | **0,0008** | +0,0040 | 0,0001 | **0,0008** |
| B1m-bge vs. B1-bge | BGE-M3, título + resumo: @menções mantidas | −0,0033 | 0,0100 | 0,0600 | +0,0007 | 0,4565 | 0,9129 |
| B2m-bge vs. B2-bge | BGE-M3, + autores: @menções mantidas | −0,0018 | 0,1252 | 0,5007 | +0,0014 | 0,1247 | 0,5219 |
| B3m-bge vs. B3-bge | BGE-M3, + revista: @menções mantidas | −0,0015 | 0,1366 | 0,5007 | +0,0014 | 0,1856 | 0,5567 |
| B4m-bge vs. B4-bge | BGE-M3, + autores + revista: @menções mantidas | −0,0017 | 0,1814 | 0,5007 | +0,0016 | 0,1044 | 0,5219 |

### 5.4 PI2: campos de metadados com as afirmações de C1 e C2 (6 comparações)

| Comparação | O que testa | Δ dev | p dev | p dev (Holm) | Δ teste | p teste | p teste (Holm) |
|---|---|---:|---:|---:|---:|---:|---:|
| B2t vs. C1 | BM25 com afirmações traduzidas: + autores | −0,0175 | 0,0024 | **0,0120** | −0,0146 | 0,0020 | **0,0060** |
| B3t vs. C1 | BM25 com afirmações traduzidas: + revista | +0,0087 | 0,0001 | **0,0006** | +0,0066 | 0,0001 | **0,0006** |
| B4t vs. C1 | BM25 com afirmações traduzidas: + autores + revista | −0,0102 | 0,0858 | 0,3432 | −0,0102 | 0,0279 | 0,0558 |
| B2t-bge vs. C2 | BGE-M3 com original + tradução: + autores | +0,0040 | 0,2306 | 0,5819 | +0,0112 | 0,0001 | **0,0006** |
| B3t-bge vs. C2 | BGE-M3 com original + tradução: + revista | +0,0004 | 0,8401 | 0,8401 | +0,0026 | 0,0808 | 0,0808 |
| B4t-bge vs. C2 | BGE-M3 com original + tradução: + autores + revista | +0,0042 | 0,1940 | 0,5819 | +0,0109 | 0,0001 | **0,0006** |

### 5.5 PI3: fusão e reordenação (9 comparações)

| Comparação | O que testa | Δ dev | p dev | p dev (Holm) | Δ teste | p teste | p teste (Holm) |
|---|---|---:|---:|---:|---:|---:|---:|
| C3 vs. C1 | fusão vs. a sua entrada BM25 | +0,0576 | 0,0001 | **0,0009** | +0,0564 | 0,0001 | **0,0009** |
| C3 vs. C2 | fusão vs. a sua entrada densa | +0,0181 | 0,0207 | **0,0414** | +0,0315 | 0,0001 | **0,0009** |
| C4 vs. C3 | bge-reranker (consulta bilingue) vs. sem reordenação | −0,0913 | 0,0001 | **0,0009** | −0,0738 | 0,0001 | **0,0009** |
| C5 vs. C3 | Qwen3 (consulta bilingue) vs. sem reordenação | +0,0882 | 0,0001 | **0,0009** | +0,0763 | 0,0001 | **0,0009** |
| C5 vs. C4 | Qwen3 vs. bge-reranker, ambos com consulta bilingue | +0,1795 | 0,0001 | **0,0009** | +0,1500 | 0,0001 | **0,0009** |
| C4-en vs. C4 | bge-reranker: consulta em inglês vs. bilingue | +0,1273 | 0,0001 | **0,0009** | +0,1194 | 0,0001 | **0,0009** |
| C5-en vs. C5 | Qwen3: consulta em inglês vs. bilingue | −0,0061 | 0,1906 | 0,1906 | +0,0021 | 0,5603 | 0,5603 |
| C4-en vs. C3 | bge-reranker (consulta em inglês) vs. sem reordenação (acrescentada depois dos resultados) | +0,0360 | 0,0001 | **0,0009** | +0,0457 | 0,0001 | **0,0009** |
| C5 vs. C4-en | Qwen3 (bilingue) vs. bge-reranker (inglês) (acrescentada depois dos resultados) | +0,0522 | 0,0001 | **0,0009** | +0,0306 | 0,0001 | **0,0009** |

As duas últimas linhas, C4-en vs. C3 e C5 vs. C4-en, foram acrescentadas depois de vistos os resultados de C4-en; o [paper/metodologia.md](paper/metodologia.md) di-lo.

## 6. PI1: recuperação lexical vs. densa, e sobreposição lexical

### 6.1 Bloco A

- **O BM25 sobre as afirmações originais (A1)** só funciona em inglês: EN 0,5086, DE 0,1471, FR 0,2050 no teste, porque os artigos estão em inglês.
- **Traduzir as afirmações (A5)** sobe o BM25 para 0,3529 em alemão e 0,4701 em francês, um ganho de +0,1570 na média oficial.
- **Os modelos densos multilingues não precisam da tradução.**
  - O BGE-M3 sobre as afirmações originais (A4) já chega a 0,4589.
  - A afirmação bilingue (A7) acrescenta +0,0099 (significativo nos dois splits).
  - A tradução sozinha (A6) acrescenta +0,0091, que só é significativo no teste.
  - A7 vs. A6 não é significativo em nenhum dos splits.
- **Tamanho do modelo.** O mE5-large é melhor do que o mE5-base (+0,0454). BGE-M3 vs. mE5-large não é significativo em nenhum dos splits (+0,0164 no dev, +0,0060 no teste).
- **O inglês é a exceção.** Em inglês, o BM25 é tão bom como o BGE-M3, ou melhor (teste: 0,5086 vs. 0,4902; dev: 0,5124 vs. 0,5099). A vantagem do modelo denso vem toda do alemão e do francês.

### 6.2 MRR@5 por sobreposição lexical

A **sobreposição lexical** é a fração das palavras de conteúdo da afirmação, em inglês, que também aparecem no título + resumo do artigo certo. As palavras de conteúdo vêm do tokenizador do BM25, sem stopwords. Nas afirmações alemãs e francesas, o texto inglês é a tradução do MarianMT.

As afirmações de cada idioma são divididas em quartis de sobreposição; uma afirmação no limite entre dois quartis fica no de baixo. O ρ de Spearman é a correlação entre a sobreposição de uma afirmação e o seu reciprocal rank (RR: o inverso da posição do artigo certo, se estiver no top 5, e 0 se não estiver).

As linhas A1 do alemão e do francês usam a afirmação original, mas a sobreposição usa a sua tradução, por isso essas linhas não seguem os quartis.

**EN** (teste): limites dos quartis 0,17; 0,32; 0,52; sobreposição mediana 0,32; afirmações por quartil 1 544; 1 514; 1 499; 1 519.

| Sistema | Q1 (menor sobreposição) | Q2 | Q3 | Q4 (maior sobreposição) | ρ de Spearman |
|---|---:|---:|---:|---:|---:|
| A1 — BM25, afirmação original | 0,044 | 0,351 | 0,715 | 0,934 | +0,747 |
| A5 — BM25, afirmação traduzida para inglês | 0,044 | 0,351 | 0,715 | 0,934 | +0,747 |
| A4 — BGE-M3, afirmação original | 0,146 | 0,398 | 0,629 | 0,796 | +0,546 |
| A7 — BGE-M3, original + tradução | 0,146 | 0,398 | 0,629 | 0,796 | +0,546 |
| C3 — RRF de C1 e C2 | 0,104 | 0,459 | 0,736 | 0,890 | +0,662 |
| C5 — C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,227 | 0,525 | 0,768 | 0,855 | +0,550 |

**DE** (teste): limites dos quartis 0,14; 0,25; 0,38; sobreposição mediana 0,25; afirmações por quartil 220; 230; 213; 213.

| Sistema | Q1 (menor sobreposição) | Q2 | Q3 | Q4 (maior sobreposição) | ρ de Spearman |
|---|---:|---:|---:|---:|---:|
| A1 — BM25, afirmação original | 0,068 | 0,097 | 0,107 | 0,323 | +0,283 |
| A5 — BM25, afirmação traduzida para inglês | 0,036 | 0,170 | 0,481 | 0,749 | +0,661 |
| A4 — BGE-M3, afirmação original | 0,257 | 0,351 | 0,440 | 0,599 | +0,315 |
| A7 — BGE-M3, original + tradução | 0,254 | 0,371 | 0,469 | 0,619 | +0,327 |
| C3 — RRF de C1 e C2 | 0,088 | 0,331 | 0,602 | 0,754 | +0,592 |
| C5 — C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,339 | 0,473 | 0,640 | 0,699 | +0,334 |

**FR** (teste): limites dos quartis 0,15; 0,31; 0,50; sobreposição mediana 0,31; afirmações por quartil 306; 315; 325; 274.

| Sistema | Q1 (menor sobreposição) | Q2 | Q3 | Q4 (maior sobreposição) | ρ de Spearman |
|---|---:|---:|---:|---:|---:|
| A1 — BM25, afirmação original | 0,093 | 0,116 | 0,243 | 0,387 | +0,326 |
| A5 — BM25, afirmação traduzida para inglês | 0,040 | 0,329 | 0,649 | 0,900 | +0,717 |
| A4 — BGE-M3, afirmação original | 0,236 | 0,442 | 0,557 | 0,692 | +0,370 |
| A7 — BGE-M3, original + tradução | 0,237 | 0,464 | 0,571 | 0,708 | +0,380 |
| C3 — RRF de C1 e C2 | 0,107 | 0,473 | 0,698 | 0,813 | +0,580 |
| C5 — C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,335 | 0,589 | 0,689 | 0,814 | +0,385 |

**EN** (dev): limites dos quartis 0,15; 0,29; 0,50; sobreposição mediana 0,29; afirmações por quartil 987; 973; 1 061; 884.

| Sistema | Q1 (menor sobreposição) | Q2 | Q3 | Q4 (maior sobreposição) | ρ de Spearman |
|---|---:|---:|---:|---:|---:|
| A1 — BM25, afirmação original | 0,046 | 0,356 | 0,719 | 0,957 | +0,747 |
| A5 — BM25, afirmação traduzida para inglês | 0,046 | 0,356 | 0,719 | 0,957 | +0,747 |
| A4 — BGE-M3, afirmação original | 0,152 | 0,446 | 0,665 | 0,794 | +0,535 |
| A7 — BGE-M3, original + tradução | 0,152 | 0,446 | 0,665 | 0,794 | +0,535 |
| C3 — RRF de C1 e C2 | 0,094 | 0,479 | 0,759 | 0,893 | +0,667 |
| C5 — C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,235 | 0,598 | 0,771 | 0,879 | +0,539 |

**DE** (dev): limites dos quartis 0,12; 0,23; 0,35; sobreposição mediana 0,23; afirmações por quartil 101; 95; 94; 96.

| Sistema | Q1 (menor sobreposição) | Q2 | Q3 | Q4 (maior sobreposição) | ρ de Spearman |
|---|---:|---:|---:|---:|---:|
| A1 — BM25, afirmação original | 0,139 | 0,065 | 0,136 | 0,282 | +0,203 |
| A5 — BM25, afirmação traduzida para inglês | 0,020 | 0,165 | 0,414 | 0,792 | +0,700 |
| A4 — BGE-M3, afirmação original | 0,281 | 0,337 | 0,385 | 0,592 | +0,297 |
| A7 — BGE-M3, original + tradução | 0,291 | 0,383 | 0,391 | 0,623 | +0,302 |
| C3 — RRF de C1 e C2 | 0,055 | 0,305 | 0,512 | 0,768 | +0,635 |
| C5 — C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,347 | 0,401 | 0,562 | 0,719 | +0,354 |

**FR** (dev): limites dos quartis 0,16; 0,29; 0,45; sobreposição mediana 0,29; afirmações por quartil 180; 175; 172; 175.

| Sistema | Q1 (menor sobreposição) | Q2 | Q3 | Q4 (maior sobreposição) | ρ de Spearman |
|---|---:|---:|---:|---:|---:|
| A1 — BM25, afirmação original | 0,088 | 0,151 | 0,208 | 0,395 | +0,319 |
| A5 — BM25, afirmação traduzida para inglês | 0,072 | 0,360 | 0,646 | 0,881 | +0,688 |
| A4 — BGE-M3, afirmação original | 0,214 | 0,483 | 0,603 | 0,782 | +0,457 |
| A7 — BGE-M3, original + tradução | 0,226 | 0,491 | 0,630 | 0,785 | +0,456 |
| C3 — RRF de C1 e C2 | 0,159 | 0,487 | 0,725 | 0,876 | +0,613 |
| C5 — C3 + Qwen3-Reranker-0.6B, consulta bilingue | 0,395 | 0,620 | 0,765 | 0,862 | +0,406 |

Conclusões (teste, inglês):
- **O BM25 depende muito mais da sobreposição do que o BGE-M3.**
  - O BM25 vai de 0,044 no quartil mais baixo a 0,934 no mais alto (ρ = +0,747).
  - O BGE-M3 vai de 0,146 a 0,796 (ρ = +0,546).
  - A recuperação densa ganha quando a sobreposição é baixa, e o BM25 quando é alta.
- **O Qwen3 (C5) ganha mais onde a sobreposição é baixa**: 0,227 no quartil mais baixo, contra 0,104 do C3.
  - No quartil mais alto, o C5 (0,855) fica abaixo do C3 (0,890) e do BM25 sozinho (0,934).
- O alemão e o francês seguem o mesmo padrão, com o BM25 traduzido (A5).

### 6.3 Complementaridade dos dois sistemas da primeira fase

**C1 vs. C2** (teste): afirmações com o artigo certo no top 5 dos dois sistemas, de um só, ou de nenhum; o oráculo fica com o melhor dos dois em cada afirmação.

| Idioma | ambos | só C1 | só C2 | nenhum | MRR@5 C1 | MRR@5 C2 | MRR@5 do oráculo |
|---|---:|---:|---:|---:|---:|---:|---:|
| en | 3 006 | 600 | 544 | 1 926 | 0,5086 | 0,4902 | 0,6019 |
| de | 313 | 74 | 152 | 337 | 0,3529 | 0,4258 | 0,5120 |
| fr | 559 | 126 | 155 | 380 | 0,4701 | 0,4904 | 0,6007 |

**A1 vs. A4** (teste): afirmações com o artigo certo no top 5 dos dois sistemas, de um só, ou de nenhum; o oráculo fica com o melhor dos dois em cada afirmação.

| Idioma | ambos | só A1 | só A4 | nenhum | MRR@5 A1 | MRR@5 A4 | MRR@5 do oráculo |
|---|---:|---:|---:|---:|---:|---:|---:|
| en | 3 006 | 600 | 544 | 1 926 | 0,5086 | 0,4902 | 0,6019 |
| de | 142 | 19 | 311 | 404 | 0,1471 | 0,4092 | 0,4313 |
| fr | 291 | 29 | 412 | 488 | 0,2050 | 0,4772 | 0,5029 |

**C3 vs. C5** (teste): afirmações com o artigo certo no top 5 dos dois sistemas, de um só, ou de nenhum; o oráculo fica com o melhor dos dois em cada afirmação.

| Idioma | ambos | só C3 | só C5 | nenhum | MRR@5 C3 | MRR@5 C5 | MRR@5 do oráculo |
|---|---:|---:|---:|---:|---:|---:|---:|
| en | 3 683 | 228 | 565 | 1 600 | 0,5448 | 0,5921 | 0,6487 |
| de | 436 | 42 | 141 | 257 | 0,4388 | 0,5349 | 0,6008 |
| fr | 702 | 44 | 156 | 318 | 0,5173 | 0,6027 | 0,6530 |

**C1 vs. C2** (dev): afirmações com o artigo certo no top 5 dos dois sistemas, de um só, ou de nenhum; o oráculo fica com o melhor dos dois em cada afirmação.

| Idioma | ambos | só C1 | só C2 | nenhum | MRR@5 C1 | MRR@5 C2 | MRR@5 do oráculo |
|---|---:|---:|---:|---:|---:|---:|---:|
| en | 1 987 | 317 | 372 | 1 229 | 0,5124 | 0,5099 | 0,6123 |
| de | 131 | 30 | 65 | 160 | 0,3437 | 0,4204 | 0,5015 |
| fr | 346 | 64 | 88 | 204 | 0,4860 | 0,5303 | 0,6220 |

**A1 vs. A4** (dev): afirmações com o artigo certo no top 5 dos dois sistemas, de um só, ou de nenhum; o oráculo fica com o melhor dos dois em cada afirmação.

| Idioma | ambos | só A1 | só A4 | nenhum | MRR@5 A1 | MRR@5 A4 | MRR@5 do oráculo |
|---|---:|---:|---:|---:|---:|---:|---:|
| en | 1 987 | 317 | 372 | 1 229 | 0,5124 | 0,5099 | 0,6123 |
| de | 68 | 6 | 118 | 194 | 0,1557 | 0,3974 | 0,4120 |
| fr | 168 | 24 | 265 | 245 | 0,2097 | 0,5181 | 0,5479 |

**C3 vs. C5** (dev): afirmações com o artigo certo no top 5 dos dois sistemas, de um só, ou de nenhum; o oráculo fica com o melhor dos dois em cada afirmação.

| Idioma | ambos | só C3 | só C5 | nenhum | MRR@5 C3 | MRR@5 C5 | MRR@5 do oráculo |
|---|---:|---:|---:|---:|---:|---:|---:|
| en | 2 397 | 132 | 406 | 970 | 0,5515 | 0,6165 | 0,6668 |
| de | 177 | 20 | 59 | 130 | 0,4053 | 0,5051 | 0,5605 |
| fr | 431 | 27 | 102 | 142 | 0,5581 | 0,6579 | 0,7123 |

- **O BM25 e o BGE-M3 acertam em afirmações diferentes.**
  - Nas afirmações inglesas do teste, 600 têm o artigo certo só no top 5 do BM25, e 544 só no do BGE-M3.
  - Escolher o melhor dos dois em cada afirmação daria 0,6019. O RRF (C3) chega a 0,5448, mais do que qualquer das suas entradas.
- **O Qwen3 também perde algumas afirmações.** Traz o artigo certo para o top 5 em muitas afirmações que o C3 falhava, mas tira-o de lá noutras. Em inglês, no teste, 565 afirmações são encontradas só pelo C5 e 228 só pelo C3.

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

| Split | Idioma | Afirmações | Nomeia a revista | Nomeia a revista (@menções mantidas) | Nomeia autor/instituição | Nomeia autor/instituição (@menções mantidas) |
|---|---|---:|---:|---:|---:|---:|
| dev | en | 3 905 | 326 (8,3%) | 530 (13,6%) | 459 (11,8%) | 511 (13,1%) |
| dev | de | 386 | 16 (4,1%) | 23 (6,0%) | 43 (11,1%) | 50 (13,0%) |
| dev | fr | 702 | 48 (6,8%) | 58 (8,3%) | 79 (11,3%) | 82 (11,7%) |
| dev | **todos** | 4 993 | 390 (7,8%) | 611 (12,2%) | 581 (11,6%) | 643 (12,9%) |
| teste | en | 6 076 | 573 (9,4%) | 849 (14,0%) | 443 (7,3%) | 522 (8,6%) |
| teste | de | 876 | 48 (5,5%) | 53 (6,1%) | 107 (12,2%) | 115 (13,1%) |
| teste | fr | 1 220 | 82 (6,7%) | 97 (8,0%) | 139 (11,4%) | 145 (11,9%) |
| teste | **todos** | 8 172 | 703 (8,6%) | 999 (12,2%) | 689 (8,4%) | 782 (9,6%) |

Manter as @menções como palavras acrescenta muitas pistas de revista, porque menções como `@TheLancet` nomeiam revistas. Acrescenta poucas pistas de autores.

### 7.2 Efeito de cada alteração, com intervalos a 95%

Cada linha é a variação do MRR@5 oficial face ao mesmo sistema sem a alteração. Os intervalos vêm do bootstrap emparelhado por grupos. São os números da figura `pi2_metadados_delta`.

| Alteração | BM25: sistemas | BM25 dev: Δ [IC 95%] | BM25 teste: Δ [IC 95%] | BGE-M3: sistemas | BGE-M3 dev: Δ [IC 95%] | BGE-M3 teste: Δ [IC 95%] |
|---|---|---:|---:|---|---:|---:|
| + autores | B2 vs. B1 | −0,0103 [−0,0188; −0,0011] | −0,0201 [−0,0271; −0,0129] | B2-bge vs. B1-bge | +0,0029 [−0,0051; +0,0107] | +0,0097 [+0,0046; +0,0148] |
| + revista | B3 vs. B1 | +0,0052 [+0,0024; +0,0083] | +0,0050 [+0,0031; +0,0071] | B3-bge vs. B1-bge | −0,0009 [−0,0050; +0,0032] | +0,0021 [−0,0006; +0,0049] |
| + autores + revista | B4 vs. B1 | −0,0053 [−0,0141; +0,0042] | −0,0161 [−0,0231; −0,0089] | B4-bge vs. B1-bge | +0,0036 [−0,0041; +0,0113] | +0,0100 [+0,0050; +0,0149] |
| + autores, com as afirmações de C1/C2 | B2t vs. C1 | −0,0175 [−0,0291; −0,0062] | −0,0146 [−0,0237; −0,0051] | B2t-bge vs. C2 | +0,0040 [−0,0026; +0,0106] | +0,0112 [+0,0061; +0,0163] |
| + revista, com as afirmações de C1/C2 | B3t vs. C1 | +0,0087 [+0,0049; +0,0128] | +0,0066 [+0,0043; +0,0091] | B3t-bge vs. C2 | +0,0004 [−0,0032; +0,0043] | +0,0026 [−0,0006; +0,0055] |
| + autores + revista, com as afirmações de C1/C2 | B4t vs. C1 | −0,0102 [−0,0219; +0,0014] | −0,0102 [−0,0192; −0,0005] | B4t-bge vs. C2 | +0,0042 [−0,0021; +0,0107] | +0,0109 [+0,0057; +0,0159] |
| @menções mantidas (título + resumo) | B1m vs. B1 | −0,0006 [−0,0013; +0,0002] | +0,0002 [−0,0005; +0,0011] | B1m-bge vs. B1-bge | −0,0033 [−0,0061; −0,0011] | +0,0007 [−0,0011; +0,0024] |
| @menções mantidas (+ autores + revista) | B4m vs. B4 | +0,0025 [+0,0010; +0,0040] | +0,0040 [+0,0023; +0,0057] | B4m-bge vs. B4-bge | −0,0017 [−0,0043; +0,0005] | +0,0016 [−0,0002; +0,0035] |

### 7.3 Truncagem a 512 tokens (BGE-M3)

Estes valores cobrem a coleção inteira, por isso são iguais nos dois splits. Os tokens são contados com o tokenizador do BGE-M3, que deixa 510 tokens para o texto.

| Texto do artigo | Campos | Mediana de tokens | Artigos com mais de 512 tokens | Autores nunca lidos | Revista nunca lida |
|---|---|---:|---:|---:|---:|
| B1 | título + resumo | 334 | 19,8% | – | – |
| B2 | título + resumo + autores | 589 | 58,4% | 20,0% | – |
| B3 | título + resumo + revista | 340 | 20,6% | – | – |
| B4 | título + resumo + autores + revista | 595 | 59,1% | – | 58,5% |

- 20% dos artigos já enchem os 512 tokens com o título + resumo, por isso o BGE-M3 nunca lê os seus autores no B2.
- O B4 põe a revista no fim, por isso o BGE-M3 nunca a lê em 58,5% dos artigos.
- O BM25 lê o texto inteiro, por isso vê todos os campos.

### 7.4 Conclusões

- **Autores.**
  - Prejudicam o BM25: −0,0201 no teste, o que é significativo, e −0,0103 no dev, o que deixa de ser significativo depois da correção de Holm.
  - Com as afirmações traduzidas, a perda é significativa nos dois splits: −0,0146 no teste e −0,0175 no dev.
  - A razão provável é o campo dos autores ser longo e cheio de nomes e de palavras de instituições que também coincidem com afirmações sem relação com o artigo.
  - Ajudam um pouco o BGE-M3: +0,0097 no teste, o que é significativo. No dev o efeito tem o mesmo sinal, mas não é significativo.
- **Revista.** Ajuda um pouco o BM25: +0,0050 no teste e +0,0052 no dev, significativo nos dois. Com as afirmações traduzidas, o ganho é +0,0066. No BGE-M3, o efeito da revista não é significativo.
- **Os ganhos vêm das afirmações que têm uma pista** (teste, todos os idiomas juntos; o apêndice E tem cada idioma):
  - Nas afirmações que nomeiam a revista, o BM25 com as afirmações traduzidas tem 0,6241 com o campo da revista (B3t), contra 0,5579 sem ele (C1). Nas outras afirmações os dois ficam quase iguais: 0,4805 e 0,4794.
  - Nas afirmações que nomeiam um autor ou uma instituição, o BGE-M3 tem 0,6507 com o campo dos autores e 0,6187 sem ele.
  - Estas afirmações são poucas: 703 de 8 172 (8,6%) nomeiam a revista e 689 de 8 172 (8,4%) um autor ou uma instituição. Isso limita o que os metadados podem acrescentar no total.
- **Manter as @menções como palavras** ajuda um pouco o BM25 quando o texto do artigo tem metadados.
  - No teste, B2m, B3m e B4m são todos significativos; B4m vs. B4 é +0,0040.
  - No dev, só o B4m é significativo (+0,0025).
  - O BM25 sobre título + resumo, e todas as variantes do BGE-M3, não mostram nenhuma mudança significativa.
- **Splits.** O dev e o teste concordam na direção de todos os efeitos significativos. Alguns efeitos só são significativos no teste, que tem mais 64% de afirmações.
- **Veredicto.** No dev, que é onde o sistema é escolhido, nenhuma alteração de metadados compensa:
  - Nenhuma é significativa no BGE-M3.
  - Os ganhos do BM25 ficam abaixo de 0,01.

  Por isso o C1 e o C2 ficam com título + resumo, como fixado depois do bloco A.

## 8. PI3: fusão e reordenação

### 8.1 Fusão

O RRF é melhor do que as suas duas entradas, nos dois splits. No teste ganha +0,0564 sobre o C1 e +0,0315 sobre o C2; no dev, +0,0576 e +0,0181.

A fusão também põe mais artigos certos entre os 100 candidatos. No teste, o Recall@100 é 0,832 no C3, contra 0,738 no C1 e 0,813 no C2. É o teto de qualquer reranker: o artigo certo de 1 349 afirmações do teste não está entre os candidatos.

### 8.2 Recall@k (média dos idiomas)

C1–C3 são rankings da primeira fase. C4 e C5 só reordenam os 100 candidatos de C3, por isso o seu Recall@100 é igual ao de C3. O apêndice C dá cada idioma.

Teste:

| Sistema | @1 | @2 | @3 | @5 | @10 | @20 | @30 | @50 | @100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C1 | 0,388 | 0,458 | 0,491 | 0,532 | 0,584 | 0,632 | 0,660 | 0,694 | 0,738 |
| C2 | 0,408 | 0,485 | 0,519 | 0,567 | 0,633 | 0,695 | 0,726 | 0,765 | 0,813 |
| C3 | 0,435 | 0,521 | 0,561 | 0,600 | 0,668 | 0,730 | 0,762 | 0,793 | 0,832 |
| C4 | 0,354 | 0,437 | 0,484 | 0,551 | 0,633 | 0,710 | 0,754 | 0,796 | 0,832 |
| C4-en | 0,484 | 0,562 | 0,601 | 0,644 | 0,697 | 0,753 | 0,779 | 0,808 | 0,832 |
| C5 | 0,507 | 0,595 | 0,638 | 0,687 | 0,736 | 0,779 | 0,801 | 0,820 | 0,832 |
| C5-en | 0,511 | 0,597 | 0,643 | 0,685 | 0,735 | 0,784 | 0,801 | 0,820 | 0,832 |

Dev:

| Sistema | @1 | @2 | @3 | @5 | @10 | @20 | @30 | @50 | @100 |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C1 | 0,394 | 0,463 | 0,498 | 0,530 | 0,573 | 0,618 | 0,645 | 0,679 | 0,726 |
| C2 | 0,430 | 0,502 | 0,539 | 0,577 | 0,640 | 0,698 | 0,730 | 0,767 | 0,805 |
| C3 | 0,443 | 0,523 | 0,559 | 0,603 | 0,665 | 0,721 | 0,746 | 0,781 | 0,822 |
| C4 | 0,337 | 0,429 | 0,479 | 0,541 | 0,624 | 0,703 | 0,743 | 0,789 | 0,822 |
| C4-en | 0,482 | 0,560 | 0,594 | 0,632 | 0,684 | 0,730 | 0,758 | 0,796 | 0,822 |
| C5 | 0,526 | 0,616 | 0,653 | 0,696 | 0,737 | 0,782 | 0,796 | 0,810 | 0,822 |
| C5-en | 0,521 | 0,609 | 0,652 | 0,687 | 0,735 | 0,779 | 0,795 | 0,809 | 0,822 |

### 8.3 O que a reordenação acrescenta, por idioma

MRR@5 de cada reranker menos o de C3:

| Split | Idioma | C3 | C4 − C3 | C4-en − C3 | C5 − C3 | C5-en − C3 |
|---|---|---:|---:|---:|---:|---:|
| dev | en | 0,5515 | +0,0082 | +0,0082 | +0,0650 | +0,0650 |
| dev | de | 0,4053 | −0,1069 | +0,0643 | +0,0998 | +0,1028 |
| dev | fr | 0,5581 | −0,1751 | +0,0355 | +0,0998 | +0,0786 |
| dev | **média** | 0,5050 | −0,0913 | +0,0360 | +0,0882 | +0,0821 |
| teste | en | 0,5448 | +0,0127 | +0,0127 | +0,0473 | +0,0473 |
| teste | de | 0,4388 | −0,1123 | +0,0636 | +0,0961 | +0,1023 |
| teste | fr | 0,5173 | −0,1218 | +0,0607 | +0,0854 | +0,0856 |
| teste | **média** | 0,5003 | −0,0738 | +0,0457 | +0,0763 | +0,0784 |

- **O Qwen3 (C5)** melhora todos os idiomas nos dois splits, sobretudo o alemão e o francês.
- **O bge-reranker com a consulta bilingue (C4)** ganha um pouco em inglês e perde 0,11–0,18 em alemão e francês.
- **O bge-reranker com a consulta em inglês (C4-en)** melhora todos os idiomas, mas menos do que o Qwen3.

### 8.4 Idioma da consulta: bilingue vs. só inglês

| Split | Idioma | C4 (bilingue) | C4-en (inglês) | Δ | C5 (bilingue) | C5-en (inglês) | Δ |
|---|---|---:|---:|---:|---:|---:|---:|
| dev | en | 0,5597 | 0,5597 | 0,0000 | 0,6165 | 0,6165 | 0,0000 |
| dev | de | 0,2984 | 0,4696 | +0,1712 | 0,5051 | 0,5081 | +0,0029 |
| dev | fr | 0,3830 | 0,5936 | +0,2106 | 0,6579 | 0,6367 | −0,0212 |
| dev | **média** | 0,4137 | 0,5410 | +0,1273 | 0,5932 | 0,5871 | −0,0061 |
| teste | en | 0,5575 | 0,5575 | 0,0000 | 0,5921 | 0,5921 | 0,0000 |
| teste | de | 0,3265 | 0,5024 | +0,1759 | 0,5349 | 0,5411 | +0,0062 |
| teste | fr | 0,3956 | 0,5780 | +0,1824 | 0,6027 | 0,6030 | +0,0002 |
| teste | **média** | 0,4265 | 0,5460 | +0,1194 | 0,5766 | 0,5787 | +0,0021 |

- Em inglês a consulta é a mesma, por isso Δ = 0.
- **bge-reranker-v2-m3:** uma consulta só em inglês ganha +0,1759 em alemão e +0,1824 em francês no teste (+0,1712 e +0,2106 no dev).
- **Qwen3:** o idioma da consulta não faz uma diferença significativa.

A experiência C4-en foi desenhada no dev depois de o C4 falhar, por isso o seu resultado no dev é exploratório; a corrida no teste é a confirmação.

### 8.5 Afirmações que um reranker melhora, deixa iguais ou piora

RR de cada afirmação depois da reordenação, comparado com o RR em C3:

| Split | Reranker | Idioma | RR melhor do que em C3 | igual | pior |
|---|---|---|---:|---:|---:|
| dev | C4 | en | 555 | 2 831 | 519 |
| dev | C4 | de | 52 | 225 | 109 |
| dev | C4 | fr | 72 | 370 | 260 |
| dev | C4-en | en | 555 | 2 831 | 519 |
| dev | C4-en | de | 70 | 272 | 44 |
| dev | C4-en | fr | 112 | 503 | 87 |
| dev | C5 | en | 786 | 2 715 | 404 |
| dev | C5 | de | 99 | 249 | 38 |
| dev | C5 | fr | 174 | 456 | 72 |
| dev | C5-en | en | 786 | 2 715 | 404 |
| dev | C5-en | de | 99 | 250 | 37 |
| dev | C5-en | fr | 153 | 476 | 73 |
| teste | C4 | en | 967 | 4 285 | 824 |
| teste | C4 | de | 116 | 501 | 259 |
| teste | C4 | fr | 147 | 716 | 357 |
| teste | C4-en | en | 967 | 4 285 | 824 |
| teste | C4-en | de | 181 | 589 | 106 |
| teste | C4-en | fr | 219 | 881 | 120 |
| teste | C5 | en | 1 146 | 4 268 | 662 |
| teste | C5 | de | 230 | 537 | 109 |
| teste | C5 | fr | 256 | 839 | 125 |
| teste | C5-en | en | 1 146 | 4 268 | 662 |
| teste | C5-en | de | 231 | 560 | 85 |
| teste | C5-en | fr | 259 | 848 | 113 |

### 8.6 Porque é que o artigo certo fica de fora

| Split | Reranker | Artigo certo fora do top 5 | …porque está fora dos 100 candidatos de C3 | …embora esteja entre eles |
|---|---|---:|---:|---:|
| dev | C4 | 1 897 | 830 | 1 067 |
| dev | C4-en | 1 748 | 830 | 918 |
| dev | C5 | 1 421 | 830 | 591 |
| dev | C5-en | 1 440 | 830 | 610 |
| teste | C4 | 3 107 | 1 349 | 1 758 |
| teste | C4-en | 2 817 | 1 349 | 1 468 |
| teste | C5 | 2 489 | 1 349 | 1 140 |
| teste | C5-en | 2 497 | 1 349 | 1 148 |

- No teste, o C5 deixa o artigo certo fora do top 5 em 2 489 afirmações.
  - Em 1 349 delas, o artigo certo não está entre os 100 candidatos de C3, por isso nenhum reranker o podia ter encontrado.
  - As outras 1 140 são erros da reordenação.
- A primeira fase é agora a maior fonte de erros do melhor sistema.
- As matrizes de transição (apêndice D) mostram para onde vai o artigo certo.
  - Por exemplo, no teste o C4 empurra 217 artigos certos da posição 1 em C3 para as posições 6–20, e 66 para as posições 21–100.
  - O C5 tira 92 artigos certos da posição 1 para as posições 6–20, e 13 para as posições 21–100.

## 9. Posição no leaderboard

O leaderboard oficial é a tabela "evaluation phase", com 37 equipas, em <https://checkthat.gitlab.io/clef2026/task1/>, copiada para [paper/leaderboard.md](paper/leaderboard.md) a 6 de dezembro. A tabela mostra onde ficariam os nossos resultados no teste: a posição pela média oficial e, entre parênteses, a posição em cada coluna de idioma.

| Sistema | Média | Posição pela média | De (posição) | En (posição) | Fr (posição) | Equipa logo acima | Equipa logo abaixo |
|---|---:|---:|---|---|---|---|---|
| C5 | 0,5766 | 16.ª | 0,5349 (17.ª) | 0,5921 (19.ª) | 0,6027 (17.ª) | BoPC (0,5940) | Cobalt (0,5746) |
| C9 | 0,6048 | 13.ª | 0,5674 | 0,6203 | 0,6268 | varytrieval (0,6388) | FELLA (0,5961) |
| C5-en | 0,5787 | 16.ª | 0,5411 (16.ª) | 0,5921 (19.ª) | 0,6030 (17.ª) | BoPC (0,5940) | Cobalt (0,5746) |
| C4-en | 0,5460 | 20.ª | 0,5024 (18.ª) | 0,5575 (24.ª) | 0,5780 (19.ª) | Os reis da bola (0,5501) | NEXA (0,5435) |
| C3 | 0,5003 | 26.ª | 0,4388 (28.ª) | 0,5448 (27.ª) | 0,5173 (31.ª) | AIR-M3-G1 (0,5062) | DELL (0,5000) |
| C2 | 0,4688 | 34.ª | 0,4258 (31.ª) | 0,4902 (34.ª) | 0,4904 (34.ª) | Infraglyph (0,4825) | SINAI-UGPLN (0,4328) |
| C1 | 0,4439 | 34.ª | 0,3529 (35.ª) | 0,5086 (32.ª) | 0,4701 (34.ª) | Infraglyph (0,4825) | SINAI-UGPLN (0,4328) |
| C4 | 0,4265 | 35.ª | 0,3265 (35.ª) | 0,5575 (24.ª) | 0,3956 (35.ª) | SINAI-UGPLN (0,4328) | CLaC@CT (0,2401) |
| A1 | 0,2869 | 35.ª | 0,1471 (35.ª) | 0,5086 (32.ª) | 0,2050 (35.ª) | SINAI-UGPLN (0,4328) | CLaC@CT (0,2401) |

- A média do leaderboard é a média simples de De, En e Fr, como a nossa.
- As equipas submeteram durante a campanha, sem as etiquetas do teste. Nós avaliámos depois de as etiquetas serem publicadas, mas não escolhemos nada no teste. A posição é indicativa, não um resultado oficial.
- O C5 é o sistema confirmado no teste. O C5-en tem mais 0,002 no teste, mas não foi o sistema escolhido no dev, e a diferença não é significativa.
- O C9, medido depois com pesos fixados no dev, tem 0,6048 no teste e ficaria em 13.º. O C6, o C7 e o C8 não entram nesta tabela: só foram corridos no dev. A secção 16 tem os números.
- Uma submissão tardia (AKSH, 0,5200), feita antes da publicação das etiquetas, aparece à parte em [paper/leaderboard.md](paper/leaderboard.md) e não entra nesta classificação.

## 10. Efeito das correções da auditoria (antes vs. depois)

O commit `5fd9920` só tinha resultados do dev, de 20 experiências. Esta tabela compara-os com os resultados do dev do código corrigido.
- "Afirmações melhores" e "Afirmações piores" contam as afirmações cujo RR mudou.
- O p vem do mesmo teste de permutação emparelhado por grupos que o nosso artigo usa, sem correção de Holm.

| ID | Antes (commit 5fd9920) | Depois | Δ média | Δ EN | Δ DE | Δ FR | Afirmações melhores | Afirmações piores | p (permutação emparelhada) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| A1 | 0,2925 | 0,2926 | +0,0001 | −0,0001 | +0,0006 | −0,0002 | 10 | 9 | 0,6384 |
| A2 | 0,4218 | 0,4219 | +0,0001 | +0,0004 | 0,0000 | −0,0002 | 8 | 10 | 0,6946 |
| A3 | 0,4585 | 0,4587 | +0,0002 | 0,0000 | +0,0005 | 0,0000 | 6 | 4 | 0,5185 |
| A4 | 0,4753 | 0,4751 | −0,0002 | +0,0001 | −0,0007 | 0,0000 | 4 | 5 | 0,4108 |
| A5 | 0,4478 | 0,4473 | −0,0004 | −0,0001 | −0,0015 | +0,0004 | 10 | 10 | 0,5404 |
| A6 | 0,4849 | 0,4852 | +0,0003 | +0,0001 | 0,0000 | +0,0008 | 6 | 3 | 0,1543 |
| A7 | 0,4871 | 0,4869 | −0,0002 | +0,0001 | −0,0004 | −0,0004 | 6 | 5 | 0,5412 |
| B1 | 0,2925 | 0,2926 | +0,0001 | −0,0001 | +0,0006 | −0,0002 | 10 | 9 | 0,6384 |
| B1-bge | 0,4753 | 0,4751 | −0,0002 | +0,0001 | −0,0007 | 0,0000 | 4 | 5 | 0,4108 |
| B2 | 0,2821 | 0,2823 | +0,0002 | +0,0004 | +0,0002 | −0,0001 | 10 | 12 | 0,2399 |
| B2-bge | 0,4780 | 0,4781 | 0,0000 | +0,0003 | −0,0006 | +0,0003 | 7 | 5 | 0,9184 |
| B3 | 0,2981 | 0,2978 | −0,0004 | 0,0000 | −0,0002 | −0,0008 | 8 | 16 | 0,2248 |
| B3-bge | 0,4742 | 0,4742 | 0,0000 | 0,0000 | −0,0003 | +0,0002 | 4 | 6 | 0,9101 |
| B4 | 0,2873 | 0,2873 | 0,0000 | −0,0001 | +0,0004 | −0,0004 | 10 | 12 | 0,9828 |
| B4-bge | 0,4789 | 0,4788 | −0,0002 | +0,0001 | −0,0006 | 0,0000 | 4 | 6 | 0,4988 |
| C1 | 0,4478 | 0,4473 | −0,0004 | −0,0001 | −0,0015 | +0,0004 | 10 | 10 | 0,5404 |
| C2 | 0,4871 | 0,4869 | −0,0002 | +0,0001 | −0,0004 | −0,0004 | 6 | 5 | 0,5412 |
| C3 | 0,5039 | 0,5050 | +0,0011 | −0,0012 | −0,0005 | +0,0049 | 58 | 54 | 0,4868 |
| C4 | 0,4140 | 0,4137 | −0,0003 | +0,0003 | −0,0020 | +0,0009 | 13 | 16 | 0,6771 |
| C5 | 0,5908 | 0,5932 | +0,0024 | +0,0051 | −0,0004 | +0,0025 | 132 | 72 | 0,1036 |

- **Primeira fase.** Nenhum sistema mudou mais de 0,0005 na média oficial, e cada um mudou o RR de menos de 25 afirmações, tudo dentro do ruído.
  - O erro do HTML que apagava texto tocava em poucos artigos certos (1,3% das afirmações inglesas do dev).
  - A ordem dos empates raramente decide o top 5.
- **C3:** +0,0011. 58 afirmações melhoraram e 54 pioraram (p = 0,4868), sobretudo por causa da nova regra de desempate do RRF.
- **C4:** −0,0003. As pontuações do bge-reranker raramente empatam, e poucas afirmações são longas o suficiente para a nova truncagem contar.
- **C5:** +0,0024, com 132 afirmações melhores e 72 piores; a diferença não é significativa (p = 0,1036).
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

| Ficheiro | Testes |
|---|---|
| `tests/test_bm25.py` | `test_tokenize_lowercases_and_drops_stopwords_and_single_letters`, `test_idf_and_lengths`, `test_shorter_paper_wins_at_equal_frequency`, `test_query_terms_add_up`, `test_fill_completes_short_lists_with_unmatched_papers` |
| `tests/test_embeddings.py` | `test_e5_prefixes`, `test_tie_breaks_by_smaller_pubkey`, `test_tie_at_the_boundary_keeps_the_smaller_pubkey`, `test_k_larger_than_the_collection`, `test_unload_moves_the_model_off_the_gpu_and_breaks_the_card_link`, `test_a_cache_cut_short_is_encoded_again` |
| `tests/test_error_analysis.py` | `test_venue_names_and_acronyms`, `test_no_match_inside_words_or_on_common_words`, `test_author_cue_needs_a_rare_word_of_the_authors_field`, `test_holm`, `test_permutation_test_and_bootstrap` |
| `tests/test_evaluate.py` | `test_rank_of`, `test_metrics_at_each_rank`, `test_mean_of_two_claims`, `test_unweighted_mean_across_languages`, `test_mrr_matches_official_scorer`, `test_short_list_keeps_the_rank`, `test_official_scorer_rejects_a_short_list`, `test_rejects_empty_input_and_unknown_language` |
| `tests/test_hybrid.py` | `test_agreement_beats_a_single_top_hit`, `test_equal_scores_go_to_the_dense_ranking`, `test_a_single_list_keeps_its_order`, `test_only_the_first_depth_papers_count` |
| `tests/test_metadata.py` | `test_build_keeps_the_fields_of_each_experiment` |
| `tests/test_preprocess.py` | `test_clean_text`, `test_inequalities_are_not_tags`, `test_mentions`, `test_join_article` |
| `tests/test_reranking.py` | `test_higher_score_comes_first`, `test_a_tie_keeps_the_candidate_order`, `test_checkpoint_is_reused_only_for_the_same_input`, `test_a_checkpoint_line_cut_short_does_not_swallow_the_next_row` |
| `tests/test_translation.py` | `test_join_keeps_english_and_adds_the_translation`, `test_cache_needs_the_same_text_and_model`, `test_a_cache_cut_short_is_read_as_empty` |
| **total** | **40** |

Desde o `5fd9920` mudaram 18 ficheiros que já existiam nesse commit, com 1 929 linhas acrescentadas e 366 retiradas; só o `src/error_analysis.py` conta 997 das linhas acrescentadas. Os resultados, as caches e os ficheiros novos não entram nesta conta.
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

| Quando | Porquê |
|---|---|
| dom 06 dez 15:47:59 | com o código revisto (desempates, checkpoints, B2t–B4t, C4-en/C5-en no teste) |
| dom 06 dez 16:34:25 | depois de corrigida a fuga de memória da GPU (os modelos passam a sair da GPU quando são descarregados) |
| dom 06 dez 17:22:40 | com um limite de memória na GPU (a primeira fase estava a transbordar para a memória partilhada) |

Depois do último relançamento, correu sem falhas. Demorou **24 h 09 min** no total, quase todo esse tempo na reordenação:

| Etapa | Início | Fim | Duração |
|---|---|---|---:|
| `main.py --split dev A1 A2 A3 A4 A5 A6 A7 B1 B2 B3 B4 B1m B2m B3m B4m B2t B3t B4t C1 C2 C3` | dom 06 dez 17:22:41 | dom 06 dez 18:11:25 | 48 min 44 s |
| `main.py --split dev C5` | dom 06 dez 18:11:25 | dom 06 dez 23:11:19 | 4 h 59 min |
| `main.py --split test A1 A2 A3 A4 A5 A6 A7 B1 B2 B3 B4 B1m B2m B3m B4m B2t B3t B4t C1 C2 C3` | dom 06 dez 23:11:19 | dom 06 dez 23:53:36 | 42 min 17 s |
| `main.py --split test C5` | dom 06 dez 23:53:36 | seg 07 dez 08:12:15 | 8 h 18 min |
| `main.py --split dev C4 C4-en C5-en` | seg 07 dez 08:12:15 | seg 07 dez 11:29:27 | 3 h 17 min |
| `main.py --split test C4 C4-en C5-en` | seg 07 dez 11:29:27 | seg 07 dez 17:30:45 | 6 h 01 min |
| `error_analysis.py --split dev` | seg 07 dez 17:30:45 | seg 07 dez 17:31:32 | 47 s |
| `error_analysis.py --split test` | seg 07 dez 17:31:32 | seg 07 dez 17:32:12 | 40 s |

Velocidade da reordenação:

| Execução | Afirmações reordenadas | Pares (afirmações × 100) | Minutos | Pares por segundo |
|---|---:|---:|---:|---:|
| dev C5 | 4 993 | 499 300 | 297,8 | 27,9 |
| teste C5 | 8 172 | 817 200 | 495,7 | 27,5 |
| dev C4 | 4 993 | 499 300 | 111,7 | 74,5 |
| teste C4 | 8 172 | 817 200 | 189,9 | 71,7 |
| dev C4-en | 1 088 | 108 800 | 24,1 | 75,2 |
| teste C4-en | 2 096 | 209 600 | 49,0 | 71,3 |
| dev C5-en | 1 088 | 108 800 | 59,2 | 30,6 |
| teste C5-en | 2 096 | 209 600 | 119,0 | 29,4 |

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

| ID | EN [IC 95%] | DE [IC 95%] | FR [IC 95%] |
|---|---|---|---|
| A1 | 0,5086 [0,481; 0,534] | 0,1471 [0,124; 0,171] | 0,2050 [0,182; 0,230] |
| A2 | 0,4769 [0,447; 0,506] | 0,3349 [0,307; 0,367] | 0,4106 [0,376; 0,445] |
| A3 | 0,5049 [0,475; 0,533] | 0,3927 [0,359; 0,426] | 0,4611 [0,426; 0,496] |
| A4 | 0,4902 [0,461; 0,518] | 0,4092 [0,377; 0,445] | 0,4772 [0,440; 0,515] |
| A5 | 0,5086 [0,481; 0,534] | 0,3529 [0,322; 0,386] | 0,4701 [0,437; 0,505] |
| A6 | 0,4902 [0,461; 0,518] | 0,4191 [0,385; 0,454] | 0,4945 [0,457; 0,532] |
| A7 | 0,4902 [0,461; 0,518] | 0,4258 [0,393; 0,462] | 0,4904 [0,453; 0,527] |
| B1 | 0,5086 [0,481; 0,534] | 0,1471 [0,124; 0,171] | 0,2050 [0,182; 0,230] |
| B1-bge | 0,4902 [0,461; 0,518] | 0,4092 [0,377; 0,445] | 0,4772 [0,440; 0,515] |
| B1m | 0,5092 [0,482; 0,534] | 0,1462 [0,124; 0,170] | 0,2060 [0,182; 0,231] |
| B1m-bge | 0,4897 [0,460; 0,517] | 0,4107 [0,378; 0,447] | 0,4783 [0,441; 0,516] |
| B2 | 0,4682 [0,442; 0,495] | 0,1493 [0,128; 0,173] | 0,1828 [0,161; 0,206] |
| B2-bge | 0,4958 [0,467; 0,523] | 0,4191 [0,387; 0,453] | 0,4910 [0,455; 0,527] |
| B2m | 0,4718 [0,446; 0,498] | 0,1510 [0,129; 0,175] | 0,1849 [0,163; 0,208] |
| B2m-bge | 0,4960 [0,467; 0,523] | 0,4225 [0,389; 0,458] | 0,4915 [0,455; 0,526] |
| B2t | 0,4682 [0,442; 0,495] | 0,3467 [0,314; 0,380] | 0,4728 [0,438; 0,508] |
| B2t-bge | 0,4958 [0,467; 0,523] | 0,4388 [0,406; 0,474] | 0,5055 [0,468; 0,541] |
| B3 | 0,5152 [0,488; 0,541] | 0,1498 [0,128; 0,174] | 0,2107 [0,187; 0,236] |
| B3-bge | 0,4922 [0,463; 0,520] | 0,4090 [0,376; 0,445] | 0,4820 [0,446; 0,518] |
| B3m | 0,5184 [0,491; 0,544] | 0,1501 [0,128; 0,174] | 0,2128 [0,189; 0,238] |
| B3m-bge | 0,4923 [0,463; 0,520] | 0,4114 [0,378; 0,449] | 0,4837 [0,448; 0,520] |
| B3t | 0,5152 [0,488; 0,541] | 0,3584 [0,328; 0,391] | 0,4780 [0,445; 0,513] |
| B3t-bge | 0,4922 [0,463; 0,520] | 0,4299 [0,397; 0,467] | 0,4921 [0,456; 0,529] |
| B4 | 0,4754 [0,449; 0,502] | 0,1493 [0,128; 0,173] | 0,1876 [0,166; 0,211] |
| B4-bge | 0,4961 [0,467; 0,523] | 0,4199 [0,387; 0,454] | 0,4908 [0,455; 0,527] |
| B4m | 0,4812 [0,455; 0,508] | 0,1525 [0,131; 0,177] | 0,1905 [0,168; 0,214] |
| B4m-bge | 0,4962 [0,467; 0,523] | 0,4234 [0,389; 0,459] | 0,4919 [0,456; 0,527] |
| B4t | 0,4754 [0,449; 0,502] | 0,3491 [0,317; 0,382] | 0,4766 [0,443; 0,512] |
| B4t-bge | 0,4961 [0,467; 0,523] | 0,4378 [0,405; 0,474] | 0,5052 [0,468; 0,542] |
| C1 | 0,5086 [0,481; 0,534] | 0,3529 [0,322; 0,386] | 0,4701 [0,437; 0,505] |
| C2 | 0,4902 [0,461; 0,518] | 0,4258 [0,393; 0,462] | 0,4904 [0,453; 0,527] |
| C3 | 0,5448 [0,516; 0,572] | 0,4388 [0,406; 0,472] | 0,5173 [0,482; 0,553] |
| C4 | 0,5575 [0,529; 0,586] | 0,3265 [0,298; 0,358] | 0,3956 [0,363; 0,430] |
| C4-en | 0,5575 [0,529; 0,586] | 0,5024 [0,469; 0,537] | 0,5780 [0,539; 0,616] |
| C5 | 0,5921 [0,562; 0,620] | 0,5349 [0,502; 0,571] | 0,6027 [0,566; 0,639] |
| C5-en | 0,5921 [0,562; 0,620] | 0,5411 [0,507; 0,579] | 0,6030 [0,567; 0,641] |

Dev:

| ID | EN [IC 95%] | DE [IC 95%] | FR [IC 95%] |
|---|---|---|---|
| A1 | 0,5124 [0,481; 0,544] | 0,1557 [0,122; 0,191] | 0,2097 [0,178; 0,244] |
| A2 | 0,4909 [0,455; 0,528] | 0,3301 [0,279; 0,383] | 0,4445 [0,404; 0,485] |
| A3 | 0,5104 [0,471; 0,550] | 0,3910 [0,338; 0,444] | 0,4748 [0,432; 0,518] |
| A4 | 0,5099 [0,472; 0,549] | 0,3974 [0,343; 0,455] | 0,5181 [0,478; 0,558] |
| A5 | 0,5124 [0,481; 0,544] | 0,3437 [0,297; 0,394] | 0,4860 [0,446; 0,525] |
| A6 | 0,5099 [0,472; 0,549] | 0,4118 [0,358; 0,468] | 0,5340 [0,495; 0,574] |
| A7 | 0,5099 [0,472; 0,549] | 0,4204 [0,366; 0,475] | 0,5303 [0,489; 0,570] |
| B1 | 0,5124 [0,481; 0,544] | 0,1557 [0,122; 0,191] | 0,2097 [0,178; 0,244] |
| B1-bge | 0,5099 [0,472; 0,549] | 0,3974 [0,343; 0,455] | 0,5181 [0,478; 0,558] |
| B1m | 0,5114 [0,481; 0,542] | 0,1557 [0,122; 0,191] | 0,2090 [0,177; 0,243] |
| B1m-bge | 0,5071 [0,469; 0,546] | 0,3920 [0,339; 0,448] | 0,5165 [0,477; 0,556] |
| B2 | 0,4779 [0,449; 0,508] | 0,1584 [0,124; 0,196] | 0,2106 [0,179; 0,247] |
| B2-bge | 0,5138 [0,477; 0,552] | 0,4045 [0,350; 0,460] | 0,5159 [0,473; 0,559] |
| B2m | 0,4803 [0,451; 0,511] | 0,1592 [0,125; 0,196] | 0,2114 [0,180; 0,247] |
| B2m-bge | 0,5121 [0,475; 0,551] | 0,3999 [0,345; 0,455] | 0,5168 [0,475; 0,558] |
| B2t | 0,4779 [0,449; 0,508] | 0,3295 [0,283; 0,378] | 0,4822 [0,442; 0,524] |
| B2t-bge | 0,5138 [0,477; 0,552] | 0,4206 [0,366; 0,477] | 0,5383 [0,496; 0,579] |
| B3 | 0,5209 [0,492; 0,551] | 0,1583 [0,124; 0,195] | 0,2141 [0,182; 0,249] |
| B3-bge | 0,5089 [0,471; 0,548] | 0,4009 [0,346; 0,459] | 0,5128 [0,472; 0,553] |
| B3m | 0,5247 [0,496; 0,555] | 0,1583 [0,124; 0,195] | 0,2143 [0,183; 0,249] |
| B3m-bge | 0,5085 [0,470; 0,548] | 0,3961 [0,340; 0,455] | 0,5136 [0,473; 0,554] |
| B3t | 0,5209 [0,492; 0,551] | 0,3502 [0,303; 0,399] | 0,4972 [0,457; 0,536] |
| B3t-bge | 0,5089 [0,471; 0,548] | 0,4186 [0,364; 0,473] | 0,5344 [0,493; 0,575] |
| B4 | 0,4850 [0,456; 0,515] | 0,1623 [0,128; 0,200] | 0,2146 [0,182; 0,251] |
| B4-bge | 0,5133 [0,477; 0,552] | 0,4065 [0,351; 0,462] | 0,5165 [0,474; 0,558] |
| B4m | 0,4905 [0,461; 0,521] | 0,1632 [0,129; 0,200] | 0,2157 [0,183; 0,252] |
| B4m-bge | 0,5122 [0,475; 0,551] | 0,4005 [0,346; 0,456] | 0,5184 [0,476; 0,559] |
| B4t | 0,4850 [0,456; 0,515] | 0,3366 [0,288; 0,385] | 0,4898 [0,449; 0,532] |
| B4t-bge | 0,5133 [0,477; 0,552] | 0,4189 [0,365; 0,475] | 0,5410 [0,499; 0,582] |
| C1 | 0,5124 [0,481; 0,544] | 0,3437 [0,297; 0,394] | 0,4860 [0,446; 0,525] |
| C2 | 0,5099 [0,472; 0,549] | 0,4204 [0,366; 0,475] | 0,5303 [0,489; 0,570] |
| C3 | 0,5515 [0,518; 0,585] | 0,4053 [0,355; 0,458] | 0,5581 [0,517; 0,599] |
| C4 | 0,5597 [0,516; 0,601] | 0,2984 [0,257; 0,343] | 0,3830 [0,347; 0,421] |
| C4-en | 0,5597 [0,516; 0,601] | 0,4696 [0,415; 0,525] | 0,5936 [0,553; 0,635] |
| C5 | 0,6165 [0,576; 0,655] | 0,5051 [0,451; 0,560] | 0,6579 [0,616; 0,699] |
| C5-en | 0,6165 [0,576; 0,655] | 0,5081 [0,453; 0,563] | 0,6367 [0,591; 0,680] |

## Apêndice B — Recall@5 e nDCG@5 por idioma

Teste:

| ID | R@5 EN | R@5 DE | R@5 FR | nDCG@5 EN | nDCG@5 DE | nDCG@5 FR |
|---|---:|---:|---:|---:|---:|---:|
| A1 | 0,5935 | 0,1838 | 0,2623 | 0,5299 | 0,1562 | 0,2193 |
| A2 | 0,5754 | 0,4578 | 0,5107 | 0,5015 | 0,3655 | 0,4356 |
| A3 | 0,6037 | 0,5046 | 0,5689 | 0,5296 | 0,4205 | 0,4881 |
| A4 | 0,5843 | 0,5171 | 0,5762 | 0,5138 | 0,4361 | 0,5020 |
| A5 | 0,5935 | 0,4418 | 0,5615 | 0,5299 | 0,3751 | 0,4930 |
| A6 | 0,5843 | 0,5183 | 0,5951 | 0,5138 | 0,4439 | 0,5196 |
| A7 | 0,5843 | 0,5308 | 0,5852 | 0,5138 | 0,4519 | 0,5141 |
| B1 | 0,5935 | 0,1838 | 0,2623 | 0,5299 | 0,1562 | 0,2193 |
| B1-bge | 0,5843 | 0,5171 | 0,5762 | 0,5138 | 0,4361 | 0,5020 |
| B1m | 0,5950 | 0,1826 | 0,2639 | 0,5307 | 0,1553 | 0,2204 |
| B1m-bge | 0,5838 | 0,5194 | 0,5770 | 0,5133 | 0,4377 | 0,5030 |
| B2 | 0,5495 | 0,1918 | 0,2385 | 0,4886 | 0,1598 | 0,1967 |
| B2-bge | 0,5920 | 0,5365 | 0,6049 | 0,5199 | 0,4484 | 0,5195 |
| B2m | 0,5537 | 0,1952 | 0,2418 | 0,4923 | 0,1620 | 0,1991 |
| B2m-bge | 0,5928 | 0,5411 | 0,6066 | 0,5203 | 0,4521 | 0,5203 |
| B2t | 0,5495 | 0,4269 | 0,5525 | 0,4886 | 0,3667 | 0,4927 |
| B2t-bge | 0,5920 | 0,5502 | 0,6041 | 0,5199 | 0,4666 | 0,5302 |
| B3 | 0,5989 | 0,1884 | 0,2672 | 0,5362 | 0,1594 | 0,2247 |
| B3-bge | 0,5872 | 0,5160 | 0,5869 | 0,5160 | 0,4357 | 0,5082 |
| B3m | 0,6025 | 0,1884 | 0,2705 | 0,5395 | 0,1596 | 0,2271 |
| B3m-bge | 0,5885 | 0,5148 | 0,5869 | 0,5163 | 0,4372 | 0,5095 |
| B3t | 0,5989 | 0,4429 | 0,5697 | 0,5362 | 0,3795 | 0,5010 |
| B3t-bge | 0,5872 | 0,5388 | 0,5902 | 0,5160 | 0,4569 | 0,5166 |
| B4 | 0,5576 | 0,1929 | 0,2451 | 0,4960 | 0,1601 | 0,2019 |
| B4-bge | 0,5922 | 0,5388 | 0,6049 | 0,5202 | 0,4496 | 0,5194 |
| B4m | 0,5632 | 0,1963 | 0,2492 | 0,5018 | 0,1634 | 0,2051 |
| B4m-bge | 0,5933 | 0,5422 | 0,6057 | 0,5205 | 0,4531 | 0,5204 |
| B4t | 0,5576 | 0,4269 | 0,5590 | 0,4960 | 0,3685 | 0,4972 |
| B4t-bge | 0,5922 | 0,5445 | 0,6033 | 0,5202 | 0,4645 | 0,5298 |
| C1 | 0,5935 | 0,4418 | 0,5615 | 0,5299 | 0,3751 | 0,4930 |
| C2 | 0,5843 | 0,5308 | 0,5852 | 0,5138 | 0,4519 | 0,5141 |
| C3 | 0,6437 | 0,5457 | 0,6115 | 0,5696 | 0,4655 | 0,5411 |
| C4 | 0,6601 | 0,4521 | 0,5393 | 0,5832 | 0,3577 | 0,4312 |
| C4-en | 0,6601 | 0,6073 | 0,6656 | 0,5832 | 0,5286 | 0,6000 |
| C5 | 0,6991 | 0,6587 | 0,7033 | 0,6190 | 0,5657 | 0,6279 |
| C5-en | 0,6991 | 0,6564 | 0,6984 | 0,6190 | 0,5699 | 0,6270 |

Dev:

| ID | R@5 EN | R@5 DE | R@5 FR | nDCG@5 EN | nDCG@5 DE | nDCG@5 FR |
|---|---:|---:|---:|---:|---:|---:|
| A1 | 0,5900 | 0,1917 | 0,2735 | 0,5319 | 0,1647 | 0,2256 |
| A2 | 0,5910 | 0,4093 | 0,5413 | 0,5160 | 0,3498 | 0,4686 |
| A3 | 0,6218 | 0,4819 | 0,5755 | 0,5382 | 0,4137 | 0,5000 |
| A4 | 0,6041 | 0,4819 | 0,6168 | 0,5335 | 0,4184 | 0,5427 |
| A5 | 0,5900 | 0,4171 | 0,5840 | 0,5319 | 0,3622 | 0,5105 |
| A6 | 0,6041 | 0,5026 | 0,6239 | 0,5335 | 0,4344 | 0,5565 |
| A7 | 0,6041 | 0,5078 | 0,6182 | 0,5335 | 0,4423 | 0,5525 |
| B1 | 0,5900 | 0,1917 | 0,2735 | 0,5319 | 0,1647 | 0,2256 |
| B1-bge | 0,6041 | 0,4819 | 0,6168 | 0,5335 | 0,4184 | 0,5427 |
| B1m | 0,5905 | 0,1917 | 0,2735 | 0,5313 | 0,1647 | 0,2251 |
| B1m-bge | 0,6049 | 0,4793 | 0,6140 | 0,5315 | 0,4137 | 0,5409 |
| B2 | 0,5649 | 0,1969 | 0,2664 | 0,4997 | 0,1680 | 0,2246 |
| B2-bge | 0,6092 | 0,4974 | 0,6125 | 0,5377 | 0,4277 | 0,5401 |
| B2m | 0,5659 | 0,1995 | 0,2678 | 0,5017 | 0,1693 | 0,2255 |
| B2m-bge | 0,6108 | 0,4948 | 0,6168 | 0,5368 | 0,4236 | 0,5419 |
| B2t | 0,5649 | 0,4016 | 0,5670 | 0,4997 | 0,3478 | 0,5036 |
| B2t-bge | 0,6092 | 0,5155 | 0,6296 | 0,5377 | 0,4445 | 0,5612 |
| B3 | 0,5964 | 0,1943 | 0,2792 | 0,5400 | 0,1673 | 0,2303 |
| B3-bge | 0,6033 | 0,4922 | 0,6111 | 0,5326 | 0,4238 | 0,5374 |
| B3m | 0,6015 | 0,1943 | 0,2821 | 0,5440 | 0,1673 | 0,2312 |
| B3m-bge | 0,6051 | 0,4845 | 0,6097 | 0,5328 | 0,4181 | 0,5376 |
| B3t | 0,5964 | 0,4223 | 0,5912 | 0,5400 | 0,3684 | 0,5206 |
| B3t-bge | 0,6033 | 0,5078 | 0,6182 | 0,5326 | 0,4409 | 0,5555 |
| B4 | 0,5700 | 0,2021 | 0,2721 | 0,5064 | 0,1723 | 0,2290 |
| B4-bge | 0,6102 | 0,5000 | 0,6097 | 0,5376 | 0,4298 | 0,5399 |
| B4m | 0,5741 | 0,2047 | 0,2749 | 0,5115 | 0,1736 | 0,2304 |
| B4m-bge | 0,6108 | 0,4974 | 0,6140 | 0,5369 | 0,4247 | 0,5424 |
| B4t | 0,5700 | 0,4093 | 0,5726 | 0,5064 | 0,3550 | 0,5107 |
| B4t-bge | 0,6102 | 0,5181 | 0,6325 | 0,5376 | 0,4440 | 0,5639 |
| C1 | 0,5900 | 0,4171 | 0,5840 | 0,5319 | 0,3622 | 0,5105 |
| C2 | 0,6041 | 0,5078 | 0,6182 | 0,5335 | 0,4423 | 0,5525 |
| C3 | 0,6476 | 0,5104 | 0,6524 | 0,5757 | 0,4314 | 0,5818 |
| C4 | 0,6528 | 0,4249 | 0,5456 | 0,5831 | 0,3300 | 0,4235 |
| C4-en | 0,6528 | 0,5596 | 0,6838 | 0,5831 | 0,4922 | 0,6162 |
| C5 | 0,7178 | 0,6114 | 0,7593 | 0,6420 | 0,5320 | 0,6832 |
| C5-en | 0,7178 | 0,6114 | 0,7322 | 0,6420 | 0,5341 | 0,6607 |

## Apêndice C — Recall@k por idioma

Teste:

| Sistema | Idioma | @1 | @2 | @3 | @5 | @10 | @20 | @30 | @50 | @100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C1 | en | 0,454 | 0,524 | 0,559 | 0,593 | 0,633 | 0,680 | 0,706 | 0,736 | 0,774 |
| C1 | de | 0,299 | 0,366 | 0,394 | 0,442 | 0,508 | 0,567 | 0,606 | 0,644 | 0,693 |
| C1 | fr | 0,412 | 0,485 | 0,521 | 0,561 | 0,612 | 0,650 | 0,669 | 0,702 | 0,748 |
| C2 | en | 0,430 | 0,509 | 0,544 | 0,584 | 0,643 | 0,701 | 0,732 | 0,769 | 0,819 |
| C2 | de | 0,364 | 0,439 | 0,471 | 0,531 | 0,602 | 0,671 | 0,707 | 0,756 | 0,801 |
| C2 | fr | 0,431 | 0,507 | 0,542 | 0,585 | 0,654 | 0,712 | 0,739 | 0,771 | 0,817 |
| C3 | en | 0,481 | 0,565 | 0,602 | 0,644 | 0,693 | 0,744 | 0,772 | 0,801 | 0,836 |
| C3 | de | 0,372 | 0,455 | 0,500 | 0,546 | 0,628 | 0,699 | 0,736 | 0,773 | 0,821 |
| C3 | fr | 0,452 | 0,543 | 0,580 | 0,611 | 0,684 | 0,748 | 0,779 | 0,807 | 0,840 |
| C4 | en | 0,493 | 0,575 | 0,615 | 0,660 | 0,712 | 0,758 | 0,788 | 0,815 | 0,836 |
| C4 | de | 0,255 | 0,333 | 0,384 | 0,452 | 0,553 | 0,659 | 0,720 | 0,772 | 0,821 |
| C4 | fr | 0,315 | 0,404 | 0,453 | 0,539 | 0,634 | 0,712 | 0,755 | 0,801 | 0,840 |
| C4-en | en | 0,493 | 0,575 | 0,615 | 0,660 | 0,712 | 0,758 | 0,788 | 0,815 | 0,836 |
| C4-en | de | 0,438 | 0,516 | 0,558 | 0,607 | 0,666 | 0,736 | 0,760 | 0,796 | 0,821 |
| C4-en | fr | 0,521 | 0,597 | 0,629 | 0,666 | 0,712 | 0,766 | 0,789 | 0,815 | 0,840 |
| C5 | en | 0,521 | 0,618 | 0,657 | 0,699 | 0,746 | 0,792 | 0,811 | 0,828 | 0,836 |
| C5 | de | 0,462 | 0,545 | 0,597 | 0,659 | 0,713 | 0,753 | 0,782 | 0,806 | 0,821 |
| C5 | fr | 0,539 | 0,622 | 0,659 | 0,703 | 0,749 | 0,792 | 0,811 | 0,825 | 0,840 |
| C5-en | en | 0,521 | 0,618 | 0,657 | 0,699 | 0,746 | 0,792 | 0,811 | 0,828 | 0,836 |
| C5-en | de | 0,473 | 0,549 | 0,602 | 0,656 | 0,716 | 0,767 | 0,787 | 0,811 | 0,821 |
| C5-en | fr | 0,539 | 0,623 | 0,670 | 0,698 | 0,743 | 0,792 | 0,807 | 0,822 | 0,840 |

Dev:

| Sistema | Idioma | @1 | @2 | @3 | @5 | @10 | @20 | @30 | @50 | @100 |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| C1 | en | 0,461 | 0,529 | 0,559 | 0,590 | 0,632 | 0,673 | 0,694 | 0,728 | 0,766 |
| C1 | de | 0,293 | 0,368 | 0,391 | 0,417 | 0,453 | 0,500 | 0,541 | 0,580 | 0,637 |
| C1 | fr | 0,427 | 0,493 | 0,543 | 0,584 | 0,634 | 0,679 | 0,701 | 0,728 | 0,774 |
| C2 | en | 0,451 | 0,524 | 0,563 | 0,604 | 0,660 | 0,716 | 0,745 | 0,782 | 0,828 |
| C2 | de | 0,365 | 0,438 | 0,464 | 0,508 | 0,578 | 0,637 | 0,679 | 0,723 | 0,759 |
| C2 | fr | 0,473 | 0,544 | 0,591 | 0,618 | 0,682 | 0,741 | 0,766 | 0,796 | 0,828 |
| C3 | en | 0,488 | 0,574 | 0,610 | 0,648 | 0,702 | 0,749 | 0,774 | 0,805 | 0,836 |
| C3 | de | 0,345 | 0,412 | 0,459 | 0,510 | 0,585 | 0,650 | 0,671 | 0,715 | 0,775 |
| C3 | fr | 0,496 | 0,584 | 0,608 | 0,652 | 0,708 | 0,764 | 0,793 | 0,825 | 0,855 |
| C4 | en | 0,500 | 0,578 | 0,614 | 0,653 | 0,706 | 0,756 | 0,783 | 0,813 | 0,836 |
| C4 | de | 0,223 | 0,313 | 0,360 | 0,425 | 0,534 | 0,627 | 0,676 | 0,731 | 0,775 |
| C4 | fr | 0,288 | 0,395 | 0,463 | 0,546 | 0,632 | 0,725 | 0,769 | 0,822 | 0,855 |
| C4-en | en | 0,500 | 0,578 | 0,614 | 0,653 | 0,706 | 0,756 | 0,783 | 0,813 | 0,836 |
| C4-en | de | 0,412 | 0,487 | 0,521 | 0,560 | 0,606 | 0,661 | 0,692 | 0,744 | 0,775 |
| C4-en | fr | 0,534 | 0,615 | 0,647 | 0,684 | 0,741 | 0,772 | 0,798 | 0,830 | 0,855 |
| C5 | en | 0,551 | 0,637 | 0,676 | 0,718 | 0,767 | 0,805 | 0,819 | 0,830 | 0,836 |
| C5 | de | 0,433 | 0,528 | 0,578 | 0,611 | 0,648 | 0,715 | 0,736 | 0,756 | 0,775 |
| C5 | fr | 0,594 | 0,682 | 0,705 | 0,759 | 0,798 | 0,826 | 0,835 | 0,842 | 0,855 |
| C5-en | en | 0,551 | 0,637 | 0,676 | 0,718 | 0,767 | 0,805 | 0,819 | 0,830 | 0,836 |
| C5-en | de | 0,438 | 0,534 | 0,578 | 0,611 | 0,658 | 0,712 | 0,733 | 0,751 | 0,775 |
| C5-en | fr | 0,574 | 0,655 | 0,701 | 0,732 | 0,781 | 0,819 | 0,833 | 0,846 | 0,855 |

## Apêndice D — Para onde a reordenação leva o artigo certo

As linhas dão a posição do artigo certo em C3; as colunas, a posição depois da reordenação. A classe ">100" quer dizer que o artigo certo não está entre os candidatos, por isso fica lá.

Teste:

**C3 → C4** (teste). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.

| Posição em C3 | 1 | 2–5 | 6–20 | 21–100 | >100 |
|---|---:|---:|---:|---:|---:|
| 1 | 2 881 | 637 | 217 | 66 | 0 |
| 2–5 | 481 | 472 | 264 | 117 | 0 |
| 6–20 | 176 | 233 | 279 | 222 | 0 |
| 21–100 | 64 | 121 | 226 | 367 | 0 |
| >100 | 0 | 0 | 0 | 0 | 1 349 |

**C3 → C4-en** (teste). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.

| Posição em C3 | 1 | 2–5 | 6–20 | 21–100 | >100 |
|---|---:|---:|---:|---:|---:|
| 1 | 3 169 | 484 | 112 | 36 | 0 |
| 2–5 | 564 | 490 | 203 | 77 | 0 |
| 6–20 | 209 | 254 | 272 | 175 | 0 |
| 21–100 | 73 | 112 | 242 | 351 | 0 |
| >100 | 0 | 0 | 0 | 0 | 1 349 |

**C3 → C5** (teste). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.

| Posição em C3 | 1 | 2–5 | 6–20 | 21–100 | >100 |
|---|---:|---:|---:|---:|---:|
| 1 | 3 236 | 460 | 92 | 13 | 0 |
| 2–5 | 613 | 512 | 167 | 42 | 0 |
| 6–20 | 264 | 293 | 247 | 106 | 0 |
| 21–100 | 113 | 192 | 248 | 225 | 0 |
| >100 | 0 | 0 | 0 | 0 | 1 349 |

**C3 → C5-en** (teste). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.

| Posição em C3 | 1 | 2–5 | 6–20 | 21–100 | >100 |
|---|---:|---:|---:|---:|---:|
| 1 | 3 260 | 442 | 88 | 11 | 0 |
| 2–5 | 621 | 507 | 167 | 39 | 0 |
| 6–20 | 253 | 295 | 258 | 104 | 0 |
| 21–100 | 101 | 196 | 261 | 220 | 0 |
| >100 | 0 | 0 | 0 | 0 | 1 349 |

Dev:

**C3 → C4** (dev). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.

| Posição em C3 | 1 | 2–5 | 6–20 | 21–100 | >100 |
|---|---:|---:|---:|---:|---:|
| 1 | 1 829 | 366 | 145 | 46 | 0 |
| 2–5 | 284 | 282 | 165 | 67 | 0 |
| 6–20 | 98 | 136 | 174 | 119 | 0 |
| 21–100 | 28 | 73 | 123 | 228 | 0 |
| >100 | 0 | 0 | 0 | 0 | 830 |

**C3 → C4-en** (dev). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.

| Posição em C3 | 1 | 2–5 | 6–20 | 21–100 | >100 |
|---|---:|---:|---:|---:|---:|
| 1 | 2 011 | 269 | 77 | 29 | 0 |
| 2–5 | 324 | 292 | 138 | 44 | 0 |
| 6–20 | 117 | 138 | 169 | 103 | 0 |
| 21–100 | 33 | 61 | 120 | 238 | 0 |
| >100 | 0 | 0 | 0 | 0 | 830 |

**C3 → C5** (dev). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.

| Posição em C3 | 1 | 2–5 | 6–20 | 21–100 | >100 |
|---|---:|---:|---:|---:|---:|
| 1 | 2 070 | 267 | 39 | 10 | 0 |
| 2–5 | 409 | 259 | 112 | 18 | 0 |
| 6–20 | 184 | 185 | 124 | 34 | 0 |
| 21–100 | 71 | 127 | 151 | 103 | 0 |
| >100 | 0 | 0 | 0 | 0 | 830 |

**C3 → C5-en** (dev). Linhas: posição do artigo certo em C3; colunas: posição depois da reordenação.

| Posição em C3 | 1 | 2–5 | 6–20 | 21–100 | >100 |
|---|---:|---:|---:|---:|---:|
| 1 | 2 074 | 260 | 40 | 12 | 0 |
| 2–5 | 400 | 269 | 112 | 17 | 0 |
| 6–20 | 183 | 181 | 129 | 34 | 0 |
| 21–100 | 65 | 121 | 158 | 108 | 0 |
| >100 | 0 | 0 | 0 | 0 | 830 |

## Apêndice E — Afirmações com e sem uma pista de metadados

MRR@5 de cada sistema nas afirmações que têm a pista e nas que não a têm. As colunas "todos" juntam os idiomas, por isso refletem sobretudo o inglês.

Teste:

**Pista `venue`** (teste) — a afirmação nomeia a revista do artigo certo: 703 afirmações com a pista (en 573, de 48, fr 82) e 7 469 sem ela.

| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 — BM25, título + resumo (o mesmo que A1) | 0,5354 | 0,4140 | 0,5851 | 0,5006 | 0,2934 | 0,1386 | 0,3303 | 0,1959 |
| B3 — BM25, + revista | 0,5975 | 0,4149 | 0,6503 | 0,5012 | 0,3201 | 0,1399 | 0,3902 | 0,1977 |
| C1 — BM25, afirmação traduzida (o mesmo que A5) | 0,5579 | 0,4794 | 0,5851 | 0,5006 | 0,4365 | 0,3481 | 0,4392 | 0,4724 |
| B3t — BM25 com as afirmações de C1, + revista | 0,6241 | 0,4805 | 0,6503 | 0,5012 | 0,5000 | 0,3501 | 0,5136 | 0,4754 |
| B1-bge — BGE-M3, título + resumo (o mesmo que A4) | 0,6106 | 0,4673 | 0,6362 | 0,4751 | 0,4347 | 0,4077 | 0,5350 | 0,4731 |
| B3-bge — BGE-M3, + revista | 0,6282 | 0,4679 | 0,6543 | 0,4753 | 0,4434 | 0,4070 | 0,5539 | 0,4768 |
| C2 — BGE-M3, original + tradução (o mesmo que A7) | 0,6072 | 0,4717 | 0,6362 | 0,4751 | 0,4122 | 0,4266 | 0,5187 | 0,4884 |
| B3t-bge — BGE-M3 com as afirmações de C2, + revista | 0,6272 | 0,4721 | 0,6543 | 0,4753 | 0,4538 | 0,4285 | 0,5394 | 0,4887 |

**Pista `venue_with_mentions`** (teste) — o mesmo, com as @menções mantidas como palavras: 999 afirmações com a pista (en 849, de 53, fr 97) e 7 173 sem ela.

| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 — BM25, título + resumo (o mesmo que A1) | 0,5408 | 0,4083 | 0,5781 | 0,4973 | 0,3035 | 0,1370 | 0,3445 | 0,1929 |
| B3 — BM25, + revista | 0,5835 | 0,4093 | 0,6209 | 0,4981 | 0,3277 | 0,1384 | 0,3952 | 0,1947 |
| B1m — BM25, título + resumo, @menções mantidas | 0,5426 | 0,4086 | 0,5790 | 0,4978 | 0,3035 | 0,1361 | 0,3548 | 0,1931 |
| B3m — BM25, + revista, @menções mantidas | 0,5987 | 0,4103 | 0,6356 | 0,4994 | 0,3465 | 0,1374 | 0,4144 | 0,1953 |
| B1-bge — BGE-M3, título + resumo (o mesmo que A4) | 0,6025 | 0,4625 | 0,6168 | 0,4697 | 0,4503 | 0,4066 | 0,5605 | 0,4700 |
| B3-bge — BGE-M3, + revista | 0,6157 | 0,4631 | 0,6300 | 0,4698 | 0,4582 | 0,4058 | 0,5765 | 0,4738 |
| B1m-bge — BGE-M3, título + resumo, @menções mantidas | 0,6012 | 0,4626 | 0,6146 | 0,4695 | 0,4651 | 0,4072 | 0,5579 | 0,4714 |
| B3m-bge — BGE-M3, + revista, @menções mantidas | 0,6204 | 0,4631 | 0,6345 | 0,4692 | 0,4796 | 0,4070 | 0,5739 | 0,4759 |

**Pista `authors`** (teste) — a afirmação nomeia um autor ou uma instituição do artigo certo: 689 afirmações com a pista (en 443, de 107, fr 139) e 7 483 sem ela.

| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 — BM25, título + resumo (o mesmo que A1) | 0,5300 | 0,4148 | 0,6078 | 0,5008 | 0,4157 | 0,1097 | 0,3701 | 0,1837 |
| B2 — BM25, + autores | 0,6576 | 0,3669 | 0,7280 | 0,4478 | 0,5296 | 0,0964 | 0,5319 | 0,1379 |
| C1 — BM25, afirmação traduzida (o mesmo que A5) | 0,5584 | 0,4795 | 0,6078 | 0,5008 | 0,5065 | 0,3315 | 0,4409 | 0,4739 |
| B2t — BM25 com as afirmações de C1, + autores | 0,7094 | 0,4325 | 0,7280 | 0,4478 | 0,6438 | 0,3054 | 0,7008 | 0,4434 |
| B1-bge — BGE-M3, título + resumo (o mesmo que A4) | 0,6187 | 0,4668 | 0,6496 | 0,4777 | 0,6154 | 0,3805 | 0,5228 | 0,4714 |
| B2-bge — BGE-M3, + autores | 0,6507 | 0,4717 | 0,6752 | 0,4816 | 0,6472 | 0,3873 | 0,5752 | 0,4802 |
| C2 — BGE-M3, original + tradução (o mesmo que A7) | 0,6284 | 0,4700 | 0,6496 | 0,4777 | 0,6385 | 0,3962 | 0,5529 | 0,4824 |
| B2t-bge — BGE-M3 com as afirmações de C2, + autores | 0,6646 | 0,4751 | 0,6752 | 0,4816 | 0,6879 | 0,4042 | 0,6131 | 0,4917 |

**Pista `authors_with_mentions`** (teste) — o mesmo, com as @menções mantidas como palavras: 782 afirmações com a pista (en 522, de 115, fr 145) e 7 390 sem ela.

| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 — BM25, título + resumo (o mesmo que A1) | 0,5186 | 0,4145 | 0,5866 | 0,5012 | 0,4064 | 0,1079 | 0,3631 | 0,1836 |
| B2 — BM25, + autores | 0,6234 | 0,3669 | 0,6774 | 0,4485 | 0,5123 | 0,0945 | 0,5168 | 0,1377 |
| B1m — BM25, título + resumo, @menções mantidas | 0,5196 | 0,4150 | 0,5866 | 0,5019 | 0,4042 | 0,1072 | 0,3700 | 0,1838 |
| B2m — BM25, + autores, @menções mantidas | 0,6514 | 0,3674 | 0,7112 | 0,4493 | 0,5239 | 0,0947 | 0,5375 | 0,1373 |
| B1-bge — BGE-M3, título + resumo (o mesmo que A4) | 0,6052 | 0,4663 | 0,6308 | 0,4770 | 0,6030 | 0,3799 | 0,5149 | 0,4721 |
| B2-bge — BGE-M3, + autores | 0,6355 | 0,4711 | 0,6553 | 0,4808 | 0,6326 | 0,3868 | 0,5666 | 0,4808 |
| B1m-bge — BGE-M3, título + resumo, @menções mantidas | 0,6063 | 0,4661 | 0,6270 | 0,4768 | 0,6165 | 0,3796 | 0,5236 | 0,4722 |
| B2m-bge — BGE-M3, + autores, @menções mantidas | 0,6497 | 0,4703 | 0,6697 | 0,4796 | 0,6551 | 0,3874 | 0,5738 | 0,4804 |

Dev:

**Pista `venue`** (dev) — a afirmação nomeia a revista do artigo certo: 390 afirmações com a pista (en 326, de 16, fr 48) e 4 603 sem ela.

| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 — BM25, título + resumo (o mesmo que A1) | 0,5288 | 0,4349 | 0,5649 | 0,5076 | 0,3750 | 0,1462 | 0,3351 | 0,2005 |
| B3 — BM25, + revista | 0,6171 | 0,4356 | 0,6614 | 0,5081 | 0,3958 | 0,1480 | 0,3896 | 0,2012 |
| C1 — BM25, afirmação traduzida (o mesmo que A5) | 0,5518 | 0,4909 | 0,5649 | 0,5076 | 0,3750 | 0,3423 | 0,5215 | 0,4834 |
| B3t — BM25 com as afirmações de C1, + revista | 0,6501 | 0,4921 | 0,6614 | 0,5081 | 0,5312 | 0,3423 | 0,6128 | 0,4887 |
| B1-bge — BGE-M3, título + resumo (o mesmo que A4) | 0,5632 | 0,4972 | 0,5552 | 0,5058 | 0,4271 | 0,3961 | 0,6632 | 0,5074 |
| B3-bge — BGE-M3, + revista | 0,5814 | 0,4943 | 0,5769 | 0,5027 | 0,4271 | 0,3998 | 0,6632 | 0,5018 |
| C2 — BGE-M3, original + tradução (o mesmo que A7) | 0,5606 | 0,5012 | 0,5552 | 0,5058 | 0,4656 | 0,4185 | 0,6285 | 0,5231 |
| B3t-bge — BGE-M3 com as afirmações de C2, + revista | 0,5829 | 0,4989 | 0,5769 | 0,5027 | 0,4813 | 0,4159 | 0,6569 | 0,5254 |

**Pista `venue_with_mentions`** (dev) — o mesmo, com as @menções mantidas como palavras: 611 afirmações com a pista (en 530, de 23, fr 58) e 4 382 sem ela.

| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 — BM25, título + resumo (o mesmo que A1) | 0,5100 | 0,4328 | 0,5434 | 0,5075 | 0,2826 | 0,1477 | 0,2945 | 0,2021 |
| B3 — BM25, + revista | 0,5653 | 0,4336 | 0,6016 | 0,5083 | 0,2971 | 0,1495 | 0,3397 | 0,2027 |
| B1m — BM25, título + resumo, @menções mantidas | 0,5061 | 0,4324 | 0,5389 | 0,5071 | 0,2826 | 0,1477 | 0,2945 | 0,2013 |
| B3m — BM25, + revista, @menções mantidas | 0,5831 | 0,4345 | 0,6221 | 0,5094 | 0,2971 | 0,1495 | 0,3397 | 0,2030 |
| B1-bge — BGE-M3, título + resumo (o mesmo que A4) | 0,5707 | 0,4928 | 0,5698 | 0,5005 | 0,4058 | 0,3969 | 0,6437 | 0,5068 |
| B3-bge — BGE-M3, + revista | 0,5804 | 0,4900 | 0,5810 | 0,4975 | 0,4058 | 0,4006 | 0,6437 | 0,5011 |
| B1m-bge — BGE-M3, título + resumo, @menções mantidas | 0,5645 | 0,4905 | 0,5648 | 0,4980 | 0,3841 | 0,3925 | 0,6328 | 0,5060 |
| B3m-bge — BGE-M3, + revista, @menções mantidas | 0,5887 | 0,4883 | 0,5904 | 0,4957 | 0,3949 | 0,3961 | 0,6494 | 0,5013 |

**Pista `authors`** (dev) — a afirmação nomeia um autor ou uma instituição do artigo certo: 581 afirmações com a pista (en 459, de 43, fr 79) e 4 412 sem ela.

| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 — BM25, título + resumo (o mesmo que A1) | 0,5247 | 0,4314 | 0,5449 | 0,5081 | 0,4070 | 0,1242 | 0,4713 | 0,1765 |
| B2 — BM25, + autores | 0,6417 | 0,3858 | 0,6397 | 0,4563 | 0,5519 | 0,1090 | 0,7019 | 0,1483 |
| C1 — BM25, afirmação traduzida (o mesmo que A5) | 0,5487 | 0,4887 | 0,5449 | 0,5081 | 0,5543 | 0,3172 | 0,5677 | 0,4756 |
| B2t — BM25 com as afirmações de C1, + autores | 0,6650 | 0,4410 | 0,6397 | 0,4563 | 0,6899 | 0,2844 | 0,7985 | 0,4421 |
| B1-bge — BGE-M3, título + resumo (o mesmo que A4) | 0,5940 | 0,4903 | 0,5550 | 0,5039 | 0,7326 | 0,3554 | 0,7451 | 0,4893 |
| B2-bge — BGE-M3, + autores | 0,6234 | 0,4901 | 0,5802 | 0,5049 | 0,8264 | 0,3517 | 0,7637 | 0,4845 |
| C2 — BGE-M3, original + tradução (o mesmo que A7) | 0,5974 | 0,4938 | 0,5550 | 0,5039 | 0,7519 | 0,3789 | 0,7595 | 0,5013 |
| B2t-bge — BGE-M3 com as afirmações de C2, + autores | 0,6252 | 0,4948 | 0,5802 | 0,5049 | 0,8167 | 0,3709 | 0,7821 | 0,5074 |

**Pista `authors_with_mentions`** (dev) — o mesmo, com as @menções mantidas como palavras: 643 afirmações com a pista (en 511, de 50, fr 82) e 4 350 sem ela.

| Sistema | todos: com | todos: sem | EN com | EN sem | DE com | DE sem | FR com | FR sem |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| B1 — BM25, título + resumo (o mesmo que A1) | 0,5226 | 0,4304 | 0,5475 | 0,5071 | 0,3700 | 0,1238 | 0,4602 | 0,1766 |
| B2 — BM25, + autores | 0,6207 | 0,3853 | 0,6221 | 0,4562 | 0,4947 | 0,1083 | 0,6884 | 0,1474 |
| B1m — BM25, título + resumo, @menções mantidas | 0,5210 | 0,4297 | 0,5456 | 0,5063 | 0,3700 | 0,1238 | 0,4602 | 0,1758 |
| B2m — BM25, + autores, @menções mantidas | 0,6387 | 0,3850 | 0,6444 | 0,4556 | 0,5013 | 0,1083 | 0,6868 | 0,1485 |
| B1-bge — BGE-M3, título + resumo (o mesmo que A4) | 0,5958 | 0,4886 | 0,5660 | 0,5015 | 0,6800 | 0,3554 | 0,7301 | 0,4901 |
| B2-bge — BGE-M3, + autores | 0,6212 | 0,4885 | 0,5882 | 0,5026 | 0,7507 | 0,3530 | 0,7480 | 0,4852 |
| B1m-bge — BGE-M3, título + resumo, @menções mantidas | 0,5895 | 0,4862 | 0,5608 | 0,4990 | 0,6590 | 0,3522 | 0,7260 | 0,4888 |
| B2m-bge — BGE-M3, + autores, @menções mantidas | 0,6222 | 0,4867 | 0,5912 | 0,5002 | 0,7380 | 0,3496 | 0,7449 | 0,4866 |
