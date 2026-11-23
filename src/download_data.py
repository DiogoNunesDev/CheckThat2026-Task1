import json
from pathlib import Path

import pandas as pd
from huggingface_hub import snapshot_download

ROOT = Path(__file__).resolve().parents[1]
REPO = "sschellhammer/CT26_Task1_SourceRetrievalForScientificWebClaims"
RAW_DIR = ROOT / "data" / "raw"

FILES = [
    "collection_data.json",
    "en_train.json",
    "en_dev.json",
    "de_train.json",
    "de_dev.json",
    "fr_train.json",
    "fr_dev.json",
    "final_en_test.json",
    "final_de_test.json",
    "final_fr_test.json",
]


def download():
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    snapshot_download(
        repo_id=REPO,
        repo_type="dataset",
        local_dir=RAW_DIR,
        allow_patterns=FILES,
    )


def read_json(name):
    with open(RAW_DIR / name, encoding="utf-8") as f:
        records = json.load(f)
    return pd.DataFrame(records)


def main():
    download()


if __name__ == "__main__":
    main()
