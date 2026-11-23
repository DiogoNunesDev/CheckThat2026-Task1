# CheckThat! 2026 — source retrieval

Retrieve the scientific paper referred to by a social-media claim. Claims are in English, German, and French. The article collection is shared and written in English.

## Layout

- `data/raw` holds the original dataset.
- `data/processed` holds the cleaned claims and the two article representations.
- `data/translations` is reserved for translated claims.
- `src` holds the pipeline scripts.
- `experiments/configs` is reserved for run settings.
- `results/rankings`, `results/metrics`, and `results/figures` hold outputs.
- `tests` holds the unit tests.
- `paper` holds the write-up.

## Setup

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run the commands below from the project root.

## Run

```powershell
python src/download_data.py
python src/explore_data.py
python src/preprocess.py
python src/bm25.py
python src/evaluate.py
python src/main.py A1
python src/main.py A2 A3 A4
python -m unittest discover -s tests
```

`src/main.py` runs the experiment names given on the command line. With no names, it runs `EXPERIMENT` (`A1`). A1 is BM25. A2–A4 are the embedding models. B1–B4 build the article text in `metadata.py` and then run BM25. A5–A7 need translation, which is not implemented yet. C3–C5 are not implemented yet.
