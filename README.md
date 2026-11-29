# CheckThat! 2026 — source retrieval

A social-media claim is given in English, German, or French. The system finds the scientific paper it refers to, inside a collection of 10 000 English papers.

The dev set is scored separately for each language with MRR@5, Recall@5, and nDCG@5.

## Layout

Each program does one job. An experiment is not a separate program: A2, A3, and A4 are the same embedding search with a different model.

- `data/raw` holds the original dataset.
- `data/processed` holds the cleaned claims and articles.
- `data/translations/claims.json` holds the German and French claims translated into English.
- `src` holds the programs.
- `results/metrics/A1.json` holds the scores of an experiment. `results/rankings/A1.jsonl` holds the top 5 papers for each dev claim. A2, A3, A5, and the rest use the same names.
- `results/embeddings` holds cached article vectors so a model is not encoded again.
- `tests` holds the unit tests.
- `paper` holds the write-up.

| File | Role |
|---|---|
| `download_data.py` | Download the official dataset |
| `explore_data.py` | Print what the files contain |
| `preprocess.py` | Clean claims and articles |
| `bm25.py` | Lexical retrieval |
| `embeddings.py` | E5-base, E5-large, and BGE-M3 |
| `translation.py` | Translate German and French claims into English |
| `metadata.py` | Build the article text used by B1–B4 |
| `hybrid.py` | Combine BM25 and embeddings |
| `reranking.py` | Reorder the top papers |
| `evaluate.py` | MRR@5, Recall@5, and nDCG@5 |
| `main.py` | Run one or more experiments |

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run the commands below from the project root. The embedding and translation models need the CUDA build of PyTorch:

```powershell
pip install torch==2.14.1+cu130 --index-url https://download.pytorch.org/whl/cu130
```

## Data

```powershell
python src/download_data.py
python src/explore_data.py
python src/preprocess.py
```

The dataset is gated. Log in with a Hugging Face account that has been granted access:

```powershell
.\.venv\Scripts\hf.exe auth login
```

## Experiments

`src/main.py` runs the names given on the command line. With no names, it runs `EXPERIMENT` in `src/main.py`, which is `A1`.

```powershell
python src/main.py A1
python src/main.py A2 A3 A4
python -m unittest discover -s tests
```

| ID | What it runs | Claims | Result |
|---|---|---|---|
| A1 | BM25 on title and abstract | Original | Done |
| A2 | multilingual-E5-base | Original | Done |
| A3 | multilingual-E5-large | Original | Done |
| A4 | BGE-M3, dense, truncated to 512 tokens | Original | Done |
| A5 | BM25 after translation into English | Translated | Done |
| A6 | BGE-M3, the best model on the dev set | Translated | Done |
| A7 | BGE-M3 | Original text plus its English translation | Done |
| B1 | BM25 and BGE-M3 | Original | Title and abstract. Done |
| B2 | BM25 and BGE-M3 | Original | Title, abstract, and authors. Done |
| B3 | BM25 and BGE-M3 | Original | Title, abstract, and venue. Done |
| B4 | BM25 and BGE-M3 | Original | Title, abstract, authors, and venue. Done |
| C1 | Best BM25: title and abstract, claims translated into English | Translated | Done |
| C2 | Best semantic model: BGE-M3 on title and abstract, original claim plus its English translation | Original plus translation | Done |
| C3 | C1 and C2 combined with RRF, using the top 100 of each | Translated BM25 plus original and translation | Done |
| C4 | C3 candidates reranked with BGE-reranker-v2-m3 | Original plus translation | Done |
| C5 | C3 candidates reranked with Qwen3-Reranker-0.6B | Original plus translation | Done |

A finished experiment writes `results/metrics/A1.json` and `results/rankings/A1.jsonl`. Replace `A1` with the experiment id. B1 writes `B1.json` for BM25 and `B1-bge.json` for BGE-M3, each with its own rankings file.
