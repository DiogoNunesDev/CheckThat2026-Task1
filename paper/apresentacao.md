# Apresentação (14 dez.) — esboço

Cerca de 12 diapositivos para 15 minutos. Os números vêm de `results/analysis/<split>/summary.md` e as figuras de `results/figures/<split>/`. Onde não se diz o split, usar o teste para o resultado final e o dev para as escolhas.

1. **O problema.** Uma afirmação numa rede social (EN, DE, FR) e 10 000 artigos científicos em inglês: qual é a fonte? Um exemplo inventado pela equipa, não do dataset (os dados não podem ser mostrados).
2. **Dados e métrica.** Tabela de splits (secção de dados). MRR@5 por idioma; a nota oficial é a média simples dos três, por isso o alemão e o francês pesam tanto como o inglês.
3. **Perguntas.** PI1 sobreposição lexical; PI2 metadados; PI3 fusão e reordenação.
4. **Sistema.** Diagrama em duas fases: BM25 (afirmação traduzida) e BGE-M3 (original + tradução), 100 candidatos cada, RRF, reranker.
5. **PI1: lexical vs. denso.** Figura `bloco_a_mrr_por_lingua`. Mensagem: o BM25 só funciona em inglês; a tradução recupera-o; os modelos densos multilingues não precisam dela, e a representação bilingue é a melhor.
6. **PI1: sobreposição lexical.** Figura `pi1_sobreposicao_lexical`. Mensagem: quando a afirmação partilha poucas palavras com o artigo, o BM25 quase nunca acerta (inglês, quartil mais baixo: 0,04 no teste); quando partilha muitas, é o melhor (0,93). O BGE-M3 varia menos, e o Qwen3 ganha sobretudo nos quartis de baixa sobreposição (0,23 no mais baixo).
7. **PI2: metadados.** Figura `pi2_metadados_delta`. Mensagem: só cerca de 9% das afirmações do teste citam a revista e 8% os autores. No teste, os autores prejudicam o BM25 (−0,020) e ajudam pouco o BGE-M3 (+0,010); a revista ajuda pouco o BM25 (+0,005); manter as @menções ajuda o BM25 em menos de 0,005. São efeitos pequenos. No dev têm o mesmo sinal, mas no BGE-M3 nenhum é significativo.
8. **PI3: fusão.** Figura `pi3_recall_por_profundidade`. Mensagem: o RRF põe mais artigos certos nos 100 candidatos do que cada sistema sozinho; esse Recall@100 é o teto da reordenação.
9. **PI3: reordenação.** Figura `pi3_reordenacao_por_lingua`. Mensagem: o Qwen3-Reranker melhora (+0,076 sobre C3 no teste). O bge-reranker com a consulta bilingue piora (−0,074), mas só em alemão e francês; com a consulta só em inglês (C4-en) melhora (+0,046). A causa era a mistura de idiomas na consulta. O Qwen3 não é afetado (C5-en ≈ C5).
10. **Resultado no teste e leaderboard.** Tabela com C3, C4-en e C5 no teste, ao lado de `paper/leaderboard.md`: C5 (0,5766) ficaria em 16.º de 37. Dizer que é uma comparação indicativa, sem fine-tuning e calculada depois da campanha.
11. **Erros.** As categorias mais frequentes nas 40 falhas lidas, com um exemplo parafraseado (não citado).
12. **Conclusões e limitações.** Zero-shot, sem usar o train; truncagem a 512 tokens; metadados só na primeira fase; o que faríamos a seguir (fine-tuning com o train, metadados no reranker, verificação com um LLM).

Diapositivo de reserva: as correções feitas depois da auditoria (limpeza do HTML, empates no RRF e no Qwen3) e o seu efeito nos resultados.
