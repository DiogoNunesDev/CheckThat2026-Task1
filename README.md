# CheckThat! 2026: recuperação da fonte científica

A tarefa parte de uma afirmação publicada numa rede social, em inglês, alemão ou francês, e pede o artigo científico a que ela se refere, numa coleção de 10 000 artigos em inglês.

A métrica é o MRR@5, calculado em cada idioma. A pontuação oficial é a média simples dos três, o que faz o alemão e o francês contarem tanto como o inglês, que tem muito mais afirmações. Calculamos também o Recall@5 e o nDCG@5. Cada ranking guarda ainda a posição do artigo certo entre os 100 primeiros (`rank_100`), e é com ela que medimos a primeira fase.

## Organização

Não há um script por experiência. A2, A3 e A4, por exemplo, são a mesma pesquisa por embeddings com modelos diferentes, e é o `src/main.py` que sabe o que cada id corre.

- `data/raw` tem o dataset original (a pasta `data/` não está no git, ver *Dados* mais abaixo).
- As afirmações e os artigos limpos ficam em `data/processed`.
- As traduções para inglês das afirmações alemãs e francesas estão em `data/translations/claims.json`. Cada entrada guarda o id da afirmação, o texto de partida e o modelo, e uma afirmação que mude é traduzida outra vez.
- `src` tem os scripts e `tests` os testes unitários. O `experiments/run_all.ps1` corre tudo de seguida, e em `paper` estão os rascunhos do artigo.
- `results/metrics/A1.json` tem os resultados de uma experiência no dev, e `results/rankings/A1.jsonl` os 5 primeiros artigos de cada afirmação do dev. Os do teste vão para `results/metrics/test/` e `results/rankings/test/`, e uma execução de verificação (`--limit`) escreve em `results/*/smoke/<split>/`.
- `results/analysis/<split>/` tem a análise de erros e os testes de significância, e `results/figures/<split>/` as figuras do artigo.
- `results/embeddings` é a cache dos vetores dos artigos. O nome do ficheiro é um hash do modelo e de todos os textos, de modo que um texto alterado volta a ser codificado. Em `results/checkpoints` fica cada afirmação já reordenada, com um hash da sua entrada, e uma reordenação interrompida (ou já terminada) não é calculada de novo. Nenhuma das duas pastas vai para o git.

| Ficheiro | Função |
|---|---|
| `download_data.py` | Descarregar o dataset oficial |
| `explore_data.py` | Mostrar o que os ficheiros contêm |
| `preprocess.py` | Limpar as afirmações e os artigos |
| `bm25.py` | Recuperação lexical |
| `embeddings.py` | E5-base, E5-large e BGE-M3 |
| `translation.py` | Traduzir para inglês as afirmações alemãs e francesas |
| `metadata.py` | Construir o texto do artigo usado em B1-B4 |
| `hybrid.py` | Combinar o BM25 e os embeddings com RRF |
| `reranking.py` | Reordenar os 100 primeiros artigos com um cross-encoder ou com o Qwen3-Reranker |
| `evaluate.py` | MRR@5, Recall@5 e nDCG@5 |
| `main.py` | Correr uma ou mais experiências |
| `error_analysis.py` | Intervalos de confiança, testes de significância, análise de erros e figuras |

## Instalação

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Os comandos correm-se na raiz do projeto. Para os embeddings, a tradução e a reordenação na GPU é preciso o PyTorch com CUDA:

```powershell
pip install torch==2.14.1+cu130 --index-url https://download.pytorch.org/whl/cu130
```

## Dados

O dataset está no Hugging Face com acesso restrito. Antes do download é preciso fazer login com uma conta que já tenha acesso:

```powershell
.\.venv\Scripts\hf.exe auth login
```

Depois:

```powershell
python src/download_data.py
python src/explore_data.py
python src/preprocess.py
```

Os organizadores partilharam os dados só para a shared task, ao abrigo de uma declaração de compromisso. A pasta `data/` fica fora do git e não publicamos nada que cite afirmações ou resumos. O `results/analysis/<split>/examples.md` cita alguns, e também está no `.gitignore`.

## Experiências

O `src/main.py` recebe as experiências na linha de comandos (sem nenhuma, corre o `A1`) e usa o dev, a não ser que se passe `--split test`. Com `--limit N` fica só com as N primeiras afirmações de cada idioma, o que dá para ver depressa se todos os passos correm sem erros.

```powershell
python src/main.py A1
python src/main.py A2 A3 A4
python src/main.py --split test C3
python src/main.py --limit 4 A1 C3 C4 C5
python -m unittest discover -s tests
```

| ID | O que corre | Afirmações |
|---|---|---|
| A1 | BM25 sobre o título e o resumo | Originais |
| A2 | multilingual-E5-base | Originais |
| A3 | multilingual-E5-large | Originais |
| A4 | BGE-M3, denso, truncado a 512 tokens | Originais |
| A5 | BM25 depois da tradução para inglês | Traduzidas |
| A6 | BGE-M3, o melhor modelo no dev | Traduzidas |
| A7 | BGE-M3 | Texto original seguido da tradução inglesa |
| B1 | BM25 e BGE-M3 sobre o título e o resumo | Originais |
| B2 | BM25 e BGE-M3 sobre o título, o resumo e os autores | Originais |
| B3 | BM25 e BGE-M3 sobre o título, o resumo e a revista | Originais |
| B4 | BM25 e BGE-M3 sobre o título, o resumo, os autores e a revista | Originais |
| B1m-B4m | B1-B4, com as @menções da afirmação mantidas como palavras (`@TheLancet` fica `The Lancet`) | Originais |
| B2t-B4t | B2-B4 com as afirmações de C1 e C2 (B1t seria o próprio C1 e C2) | Traduzidas no BM25; original e tradução no BGE-M3 |
| C1 | O melhor BM25: A5 | Traduzidas |
| C2 | O melhor modelo semântico: A7 | Original e tradução |
| C3 | C1 e C2 combinados com RRF, sobre os 100 primeiros de cada | Como em C1 e C2 |
| C4 | Candidatos de C3 reordenados com o bge-reranker-v2-m3 | Original e tradução |
| C4-en | C4 com a tradução inglesa como consulta | Traduzidas |
| C5 | Candidatos de C3 reordenados com o Qwen3-Reranker-0.6B | Original e tradução |
| C5-en | C5 com a tradução inglesa como consulta | Traduzidas |
| C6 | Candidatos de C3 reordenados com o Qwen3-Reranker-4B | Original e tradução |
| C7 | C5 com 1024 tokens de contexto no reranker | Original e tradução |
| C8 | C7 com a revista e os nomes dos autores antes do resumo | Original e tradução |
| C9 | Soma ponderada das pontuações de C1, C2 e C5, com pesos escolhidos no dev | Como em C1, C2 e C5 |

Uma experiência terminada grava `results/metrics/A1.json` e `results/rankings/A1.jsonl`, com o id da experiência no lugar de `A1`. O B1 grava `B1.json` para o BM25 e `B1-bge.json` para o BGE-M3, cada um com o seu ficheiro de rankings.

Atenção à ordem. O C4-en e o C5-en reaproveitam as linhas inglesas do C4 e do C5 (uma afirmação inglesa não tem tradução), logo o C4 tem de correr antes do C4-en e o C5 antes do C5-en. O C9 no teste lê os pesos guardados pela execução no dev, que também tem de vir primeiro.

`python src/evaluate.py results/rankings/C5.jsonl ...` volta a avaliar rankings já feitos e mostra o MRR@5 de cada idioma.

## Correr tudo

```powershell
powershell -ExecutionPolicy Bypass -File experiments\run_all.ps1
```

O script corre os blocos A e B e as experiências C1 a C5 (com o C4-en e o C5-en) no dev e no teste, e no fim a análise dos dois splits. As variantes C6-C9 não estão no script e correm-se à parte com o `main.py`. Na nossa RTX 2060 (6 GB) a execução demorou cerca de 24 horas, quase todas a reordenar 100 candidatos para cada uma das 4 993 afirmações do dev e das 8 172 do teste. O registo fica em `results/logs/run_all.log`.

Se parar a meio, é só voltar a correr o script. As reordenações já feitas são lidas dos checkpoints e as primeiras fases são rápidas com as caches. Convém desligar a suspensão automática do Windows antes de começar, porque se o PC adormecer a execução fica parada até alguém o acordar.

## Análise

```powershell
python src/error_analysis.py
python src/error_analysis.py --split test
python experiments/estimate_test.py
```

No dev inglês há cerca de cinco afirmações por artigo, e as afirmações sobre o mesmo artigo não são independentes. É por isso que a estatística reamostra artigos e não afirmações. Os intervalos de confiança vêm de um bootstrap que reamostra os artigos certos dentro de cada idioma, e para comparar dois sistemas usamos um teste de permutação emparelhado, com trocas de sinal sobre os mesmos grupos. Os dois trabalham sobre a média oficial dos três idiomas, e os valores-p são corrigidos com o método de Holm dentro de cada família de comparações.

A análise mede ainda a sobreposição lexical entre a afirmação e o artigo (PI1), as pistas de revista e de autores nas afirmações (PI2) e quanto a reordenação desloca o artigo certo (PI3). As tabelas ficam no `summary.md` de cada split.

O [RESULTS.md](RESULTS.md) junta os resultados finais dos dois splits e todas as comparações. Os números não são copiados à mão. O `experiments/build_results_md.py` preenche o texto de `experiments/RESULTS.template.md` com os valores dos JSON, e quando algum resultado muda chega voltar a corrê-lo.

O C6, o C7 e o C8 só foram corridos no dev, porque não houve tempo de GPU para o teste. O `experiments/estimate_test.py` estima o MRR@5 deles no teste a partir do dev, com o C5 como âncora, e confirma o método nos sistemas que têm teste. O resultado vai para `results/analysis/test/estimate.json`, que o RESULTS.md usa. São estimativas e estão sempre marcadas como tal.

## Decisões que mudam os resultados

- A limpeza só tira as etiquetas HTML de uma lista fechada e as etiquetas XML com prefixo, como `<jats:p>`. O texto dos índices fica (`CO<sub>2</sub>` passa a `CO2`). Um padrão genérico como `<[^>]+>` apagaria texto como `p < 0.05 ... n > 100`, às vezes a maior parte de um resumo.
- Com o RRF, muitos artigos ficam com a mesma pontuação. Nos empates ganha a melhor posição no modelo denso e depois a melhor posição no BM25. O `pubkey` só desempata no fim, porque não diz nada sobre a relevância. Nos empates do reranker fica a ordem do C3.
- A pontuação do Qwen3-Reranker é `log P(yes) - log P(no)`, calculada em precisão simples. Com `P(yes)` em meia precisão, muitos candidatos ficariam com exatamente 1,0 e a ordem entre eles ficaria a cargo da regra de desempate.
- Todas as fases ordenam 100 artigos. Os rankings guardam a posição do artigo certo entre eles (`rank_100`), para a análise poder ver onde ele estava antes e depois da reordenação.
- As caches de embeddings e de traduções usam o próprio texto como chave. Se a limpeza ou as afirmações mudarem, os vetores e as traduções são calculados de novo.
