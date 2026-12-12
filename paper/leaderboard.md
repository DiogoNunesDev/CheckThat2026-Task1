# Leaderboard oficial do CheckThat! 2026, tarefa 1

Fonte: <https://checkthat.gitlab.io/clef2026/task1/>, tabela "evaluation phase" (consultada a 6 dez. 2026). MRR@5 por idioma. A média ("Avg.") é a média simples de De, En e Fr (a página não o diz, mas é o que os números dão: Claim2Source, (0,7153 + 0,7819 + 0,7912)/3 = 0,7628).

| # | Equipa | Média | De | En | Fr |
|---:|---|---:|---:|---:|---:|
| 1 | Claim2Source | 0.7628 | 0.7153 | 0.7819 | 0.7912 |
| 2 | Outsider | 0.7580 | 0.7228 | 0.7802 | 0.7709 |
| 3 | Boyes Boys | 0.7464 | 0.7070 | 0.7571 | 0.7752 |
| 4 | CheckMate | 0.7194 | 0.6861 | 0.7343 | 0.7378 |
| 5 | RETRIX | 0.7108 | 0.6806 | 0.7117 | 0.7400 |
| 6 | MeVer@CERTH | 0.6839 | 0.6615 | 0.6829 | 0.7074 |
| 7 | PEI | 0.6819 | 0.6455 | 0.6980 | 0.7021 |
| 8 | AlexCheck | 0.6597 | 0.6228 | 0.6650 | 0.6912 |
| 9 | LeaderboardAddicts | 0.6489 | 0.6319 | 0.6528 | 0.6620 |
| 10 | Awakened | 0.6405 | 0.6130 | 0.6443 | 0.6642 |
| 11 | MG_CheckThat2026 | 0.6394 | 0.5971 | 0.6382 | 0.6828 |
| 12 | varytrieval | 0.6388 | 0.5815 | 0.6914 | 0.6436 |
| 13 | FELLA | 0.5961 | 0.5638 | 0.6062 | 0.6183 |
| 14 | Galaxy | 0.5959 | 0.5603 | 0.6020 | 0.6255 |
| 15 | BoPC | 0.5940 | 0.5620 | 0.5930 | 0.6270 |
| 16 | Cobalt | 0.5746 | 0.5407 | 0.5775 | 0.6057 |
| 17 | FactX | 0.5677 | 0.5208 | 0.5973 | 0.5850 |
| 18 | KhyontekAI | 0.5565 | 0.5014 | 0.5961 | 0.5719 |
| 19 | Os reis da bola | 0.5501 | 0.4899 | 0.5739 | 0.5864 |
| 20 | NEXA | 0.5435 | 0.4870 | 0.5697 | 0.5738 |
| 21 | meth3group2 | 0.5429 | 0.4989 | 0.5652 | 0.5647 |
| 22 | Performers | 0.5332 | 0.4915 | 0.5422 | 0.5659 |
| 23 | CheckThat-Task1-Methodology1-Group1 | 0.5137 | 0.4571 | 0.5469 | 0.5371 |
| 24 | SAGASU | 0.5098 | 0.4379 | 0.5606 | 0.5309 |
| 25 | AIR-M3-G1 | 0.5062 | 0.4493 | 0.5248 | 0.5445 |
| 26 | DELL | 0.5000 | 0.4461 | 0.5302 | 0.5238 |
| 27 | DSPY | 0.4972 | 0.4657 | 0.4858 | 0.5400 |
| 28 | mailuefterl | 0.4926 | 0.4157 | 0.5570 | 0.5051 |
| 29 | FMI-BioNLP-AAC | 0.4901 | 0.4354 | 0.4879 | 0.5470 |
| 30 | CheckMates | 0.4891 | 0.4119 | 0.5381 | 0.5174 |
| 31 | Jesters | 0.4881 | 0.4548 | 0.4798 | 0.5296 |
| 32 | Unibuc-NLP | 0.4870 | 0.4072 | 0.5548 | 0.4992 |
| 33 | Infraglyph | 0.4825 | 0.4319 | 0.5056 | 0.5099 |
| 34 | SINAI-UGPLN | 0.4328 | 0.3734 | 0.4943 | 0.4306 |
| 35 | CLaC@CT | 0.2401 | 0.1286 | 0.4535 | 0.1382 |
| 36 | Group1 | 0.2346 | 0.0854 | 0.5348 | 0.0835 |
| 37 | Sciclaim Seekers | -1 | -1 | 0.6439 | -1 |

Submissão tardia, antes da publicação das etiquetas do teste: AKSH, 0.5200 (De 0.4529, En 0.5724, Fr 0.5345).

As equipas submeteram durante a campanha, sem conhecer as etiquetas do teste. Os nossos resultados no teste foram calculados depois, com as etiquetas publicadas, mas sem escolher nada no teste: a comparação é indicativa, não uma posição oficial.

## Onde ficariam os nossos sistemas

MRR@5 no teste (`results/analysis/test/summary.md`) e a posição que teriam entre as 37 equipas. O sistema final é C5, escolhido no dev entre as configurações planeadas. C9 é uma variante feita depois dessa escolha, com os pesos fixados no dev, e é o melhor resultado medido no teste.

| Sistema | Média | De | En | Fr | Posição |
|---|---:|---:|---:|---:|---|
| C9 (soma ponderada de BM25, BGE-M3 e Qwen3) | 0.6048 | 0.5674 | 0.6203 | 0.6268 | 13.ª, entre varytrieval (0.6388) e FELLA (0.5961) |
| C5 (C3 + Qwen3-Reranker) | 0.5766 | 0.5349 | 0.5921 | 0.6027 | 16.ª, entre BoPC (0.5940) e Cobalt (0.5746) |
| C4-en (C3 + bge-reranker, consulta EN) | 0.5460 | 0.5024 | 0.5575 | 0.5780 | 20.ª, entre Os reis da bola (0.5501) e NEXA (0.5435) |
| C3 (RRF de BM25 e BGE-M3) | 0.5003 | 0.4388 | 0.5448 | 0.5173 | 26.ª, entre AIR-M3-G1 (0.5062) e DELL (0.5000) |
| A1 (BM25) | 0.2869 | 0.1471 | 0.5086 | 0.2050 | 35.ª, entre SINAI-UGPLN (0.4328) e CLaC@CT (0.2401) |

C5-en tem 0.5787 no teste, mais 0,002 do que C5, mas não foi o sistema escolhido no dev (0.5871 contra 0.5932) e a diferença não é significativa.

## Estimativas para sistemas sem teste

C6, C7 e C8 só foram corridos no dev. Os valores abaixo não são medidos. São estimativas do MRR@5 no teste, feitas a partir do dev com C5 como âncora (`experiments/estimate_test.py`, `results/analysis/test/estimate.json`; o método está em `resultados.md`). Em cinco sistemas com teste conhecido, a estimativa ficou sempre abaixo do valor medido, com erros entre -0,0018 e -0,0210.

| Sistema | Dev | Teste estimado [IC 95%] | Posição estimada | Intervalo de posições |
|---|---:|---|---|---|
| C6 (C3 + Qwen3-Reranker-4B) | 0.6585 | 0.6526 [0.6333; 0.6730] | 9.ª, entre AlexCheck (0.6597) e LeaderboardAddicts (0.6489) | 8.ª a 13.ª |
| C8 (C7 + revista e autores) | 0.6127 | 0.6022 [0.5820; 0.6225] | 13.ª, entre varytrieval (0.6388) e FELLA (0.5961) | 13.ª a 16.ª |
| C7 (C3 + Qwen3-Reranker, 1024 tokens) | 0.5978 | 0.5844 [0.5655; 0.6036] | 16.ª, entre BoPC (0.5940) e Cobalt (0.5746) | 13.ª a 18.ª |

Para chegar ao 5.º lugar (RETRIX, 0.7108), seriam precisos mais 0,058 sobre a estimativa do C6.
