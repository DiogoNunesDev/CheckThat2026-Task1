from download_data import FILES, RAW_DIR, read_json


def main():
    if not (RAW_DIR / "collection_data.json").exists():
        raise SystemExit("Raw data is missing. Run src/download_data.py first.")

    collection = read_json("collection_data.json")
    collection_ids = set(collection["pubkey"].astype(str))

    print("\n=== COLLECTION (10 000 publications) ===")
    print(f"rows: {len(collection)}")
    print(f"columns: {list(collection.columns)}")
    print(f"unique pubkeys: {collection['pubkey'].nunique()}")
    print("missing values:")
    print(collection.isna().sum().to_string())
    print("\nexample publication:")
    example = collection.iloc[0]
    for column in collection.columns:
        text = str(example[column]).replace("\n", " ")
        print(f"  {column}: {text[:180]}")

    print("\n=== CLAIMS ===")
    for name in FILES[1:]:
        table = read_json(name)
        print(f"\n{name}")
        print(f"  rows: {len(table)}")
        print(f"  columns: {list(table.columns)}")
        print(f"  missing values: {table.isna().sum().to_dict()}")
        if "pubkey" in table.columns:
            ids = set(table["pubkey"].astype(str))
            missing = ids - collection_ids
            print(f"  unique pubkeys: {len(ids)}")
            print(f"  pubkeys missing from the collection: {len(missing)}")
        text = str(table.iloc[0]["text"]).replace("\n", " ")
        print(f"  example: {text[:220]}")

    print("\n=== EMPTY FIELDS AND LENGTHS ===")
    for column in ["title", "abstract", "venue", "authors"]:
        empty = (collection[column].astype(str).str.strip() == "").sum()
        median = int(collection[column].astype(str).str.len().median())
        print(f"collection {column}: {empty} empty, median {median} characters")

    print("\n=== ARTICLES SHARED ACROSS SPLITS ===")
    for language in ["en", "de", "fr"]:
        groups = {}
        for split, name in [
            ("train", f"{language}_train.json"),
            ("dev", f"{language}_dev.json"),
            ("test", f"final_{language}_test.json"),
        ]:
            table = read_json(name)
            groups[split] = set(table["pubkey"].astype(str))
            median = int(table["text"].astype(str).str.len().median())
            print(
                f"{language} {split}: {len(table)} claims, "
                f"{len(groups[split])} articles, median text length {median}"
            )
        print(f"  train and dev share articles: {len(groups['train'] & groups['dev'])}")
        print(f"  train and test share articles: {len(groups['train'] & groups['test'])}")
        print(f"  dev and test share articles: {len(groups['dev'] & groups['test'])}")


if __name__ == "__main__":
    main()
