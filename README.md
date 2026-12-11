# CheckThat! 2026 — recuperação da fonte científica

É dada uma afirmação publicada numa rede social, em inglês, alemão ou francês. O sistema procura o artigo científico a que ela se refere, numa coleção de 10 000 artigos em inglês.

Cada idioma é avaliado com MRR@5. A pontuação oficial é a média simples dos três idiomas, por isso o alemão e o francês contam tanto como o inglês, apesar de o inglês ter muito mais afirmações. Também se calculam o Recall@5 e o nDCG@5, e cada ranking guarda a posição do artigo certo entre os 100 primeiros (`rank_100`), que mede a primeira fase.

## Organização

Cada programa faz uma só coisa. Uma experiência não é um programa à parte: A2, A3 e A4 são a mesma pesquisa por embeddings, com modelos diferentes.

- `data/raw` tem o dataset original. A pasta `data/` não está no git: ver *Dados*, mais abaixo.
- `data/processed` tem as afirmações e os artigos limpos.
- `data/translations/claims.json` tem as afirmações alemãs e francesas traduzidas para inglês, indexadas pelo id da afirmação, com o texto de partida e o modelo, para que uma afirmação alterada volte a ser traduzida.
- `src` tem os programas, `tests` os testes unitários, `experiments/run_all.ps1` a corrida completa e `paper` os rascunhos do nosso artigo.
- `results/metrics/A1.json` tem os resultados de uma experiência no dev, e `results/rankings/A1.jsonl` os 5 primeiros artigos de cada afirmação do dev. Os resultados do teste vão para `results/metrics/test/` e `results/rankings/test/`. Uma corrida de verificação (`--limit`) vai para `results/*/smoke/<split>/`.
- `results/analysis/<split>/` tem a análise de erros e os testes de significância, e `results/figures/<split>/` as figuras do nosso artigo.
- `results/embeddings` guarda em cache os vetores dos artigos; o nome do ficheiro é um hash do modelo e de todos os textos dos artigos, por isso um texto alterado volta a ser codificado. `results/checkpoints` guarda cada afirmação reordenada com uma impressão digital da sua entrada, para que uma reordenação interrompida ou terminada não seja calculada de novo. Nenhuma das duas pastas está no git.

| Ficheiro | Função |
|---|---|
| `download_data.py` | Descarregar o dataset oficial |
| `explore_data.py` | Mostrar o que os ficheiros contêm |
| `preprocess.py` | Limpar as afirmações e os artigos |
| `bm25.py` | Recuperação lexical |
| `embeddings.py` | E5-base, E5-large e BGE-M3 |
| `translation.py` | Traduzir para inglês as afirmações alemãs e francesas |
| `metadata.py` | Construir o texto do artigo usado em B1–B4 |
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

Os comandos abaixo correm-se a partir da raiz do projeto. Os modelos de embeddings, de tradução e de reordenação precisam da versão do PyTorch com CUDA:

```powershell
pip install torch==2.14.1+cu130 --index-url https://download.pytorch.org/whl/cu130
```

## Dados

```powershell
python src/download_data.py
python src/explore_data.py
python src/preprocess.py
```

O dataset tem acesso restrito. É preciso entrar com uma conta do Hugging Face a que tenha sido dado acesso:

```powershell
.\.venv\Scripts\hf.exe auth login
```

Os organizadores partilharam os dados só para a shared task, ao abrigo de uma declaração de compromisso. A pasta `data/` não pode ir para o git, e não se pode publicar nada que cite afirmações ou resumos. O `results/analysis/<split>/examples.md` cita-os, por isso o git ignora-o.

## Experiências

O `src/main.py` corre as experiências indicadas na linha de comandos. Sem nomes, corre o `A1`. Usa o split dev, a não ser que se indique `--split test`. `--limit N` fica só com as N primeiras afirmações de cada idioma, o que serve para verificar depressa que todos os passos correm.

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
| B1m–B4m | B1–B4, com as @menções da afirmação mantidas como palavras (`@TheLancet` fica `The Lancet`) | Originais |
| B2t–B4t | B2–B4 com as afirmações de C1 e C2 (B1t seria o próprio C1 e C2) | Traduzidas no BM25; original e tradução no BGE-M3 |
| C1 | O melhor BM25: A5 | Traduzidas |
| C2 | O melhor modelo semântico: A7 | Original e tradução |
| C3 | C1 e C2 combinados com RRF, sobre os 100 primeiros de cada | Como em C1 e C2 |
| C4 | Candidatos de C3 reordenados com o bge-reranker-v2-m3 | Original e tradução |
| C4-en | C4 com a tradução inglesa como consulta | Traduzidas |
| C5 | Candidatos de C3 reordenados com o Qwen3-Reranker-0.6B | Original e tradução |
| C5-en | C5 com a tradução inglesa como consulta | Traduzidas |

Uma experiência terminada grava `results/metrics/A1.json` e `results/rankings/A1.jsonl`, com o id da experiência no lugar de `A1`. O B1 grava `B1.json` para o BM25 e `B1-bge.json` para o BGE-M3, cada um com o seu ficheiro de rankings. C4-en e C5-en reutilizam as linhas inglesas de C4 e C5, porque uma afirmação inglesa não tem tradução; por isso o C4 ou o C5 tem de correr primeiro.

`python src/evaluate.py results/rankings/C5.jsonl ...` volta a avaliar rankings já feitos e mostra o MRR@5 de cada idioma.

## Correr tudo

```powershell
powershell -ExecutionPolicy Bypass -File experiments\run_all.ps1
```

O script corre todas as experiências no dev e no teste e, depois, a análise dos dois splits. Numa RTX 2060 (6 GB) demora cerca de 24 horas, quase todas na reordenação: 100 candidatos para cada uma das 4 993 afirmações do dev e das 8 172 do teste. O registo fica em `results/logs/run_all.log`. Se o script for corrido de novo depois de uma paragem, continua onde parou: uma reordenação terminada é lida do seu checkpoint, e as primeiras fases são rápidas com as caches. Enquanto corre, o script impede o Windows de entrar em suspensão; não muda nenhuma definição de energia.

Para acompanhar a corrida, basta abrir uma segunda janela com `powershell -ExecutionPolicy Bypass -File experiments\progress.ps1`. Mostra os passos feitos e em curso, quantas afirmações o reranker já terminou, o estado da GPU e uma estimativa do tempo que falta. Fechar essa janela não para a corrida.

## Análise

```powershell
python src/error_analysis.py
python src/error_analysis.py --split test
```

As afirmações sobre o mesmo artigo não são independentes (o dev inglês tem cerca de cinco afirmações por artigo). Por isso os intervalos de confiança vêm de um bootstrap que reamostra os artigos certos dentro de cada idioma, e as comparações emparelhadas usam um teste de permutação com trocas de sinal sobre os mesmos grupos, ambos sobre a média oficial dos três idiomas. Os valores-p são corrigidos com o método de Holm dentro de cada família de comparações. A análise mede também a sobreposição lexical (PI1), as pistas de revista e de autores nas afirmações (PI2) e quanto a reordenação desloca o artigo certo (PI3). O `summary.md` tem todas as tabelas. O [RESULTS.md](RESULTS.md) reúne os resultados finais dos dois splits, todas as comparações e todas as alterações feitas desde o commit `5fd9920`; `python experiments/build_results_md.py` volta a escrevê-lo a partir dos resultados.

## Decisões que mudam os resultados

- **HTML nos artigos.** A primeira limpeza tirava tudo o que estava entre `<` e `>`, o que também apagava texto como `p < 0.05 ... n > 100`, às vezes a maior parte de um resumo. A limpeza tira agora só as etiquetas HTML de uma lista fechada e as etiquetas XML com prefixo, como `<jats:p>`, e mantém o texto dos índices (`CO<sub>2</sub>` fica `CO2`).
- **Empates.** O RRF dá a mesma pontuação a muitos artigos. Os empates iam para o `pubkey` mais pequeno; agora vão para a melhor posição no modelo denso e, depois, para a melhor posição no BM25, e um empate entre pontuações do reranker mantém a ordem de C3. O Qwen3-Reranker pontuava `P(yes)` em meia precisão, o que arredonda muitos candidatos para exatamente 1,0; agora pontua `log P(yes) − log P(no)` em precisão simples.
- **Profundidade.** Todas as fases ordenam 100 artigos, e os rankings guardam a posição do artigo certo entre eles (`rank_100`), para que a análise veja onde ele estava antes e depois da reordenação.
- **Caches.** Os embeddings e as traduções ficam em cache pelo conteúdo, não pela posição, por isso uma mudança na limpeza ou nas afirmações não pode reutilizar vetores desatualizados.
