"""Parse Starling Bank CSV statements into normalized format."""

import pandas as pd
from pathlib import Path


def parse_starling_file(filepath: Path, person: str) -> pd.DataFrame:
    """Parse a single Starling CSV file.

    Args:
        filepath: Path to the CSV file
        person: Owner of the account (nathan or alex)

    Returns:
        DataFrame with normalized columns
    """
    df = pd.read_csv(filepath)

    # Determine direction from amount sign
    df["direction"] = df["Amount (GBP)"].apply(lambda x: "incoming" if x > 0 else "outgoing")

    # Build normalized dataframe
    normalized = pd.DataFrame({
        "date": pd.to_datetime(df["Date"], format="%d/%m/%Y").dt.strftime("%Y-%m-%d"),
        "person": person,
        "currency": "GBP",
        "amount": df["Amount (GBP)"].abs(),
        "direction": df["direction"],
        "description": df["Spending Category"].fillna("") + " - " + df["Reference"].fillna(""),
        "vendor": df["Counter Party"],
        "source": "starling",
        "transaction_id": df["Reference"],
    })

    return normalized


def parse_all_starling(raw_dir: Path, output_path: Path) -> pd.DataFrame:
    """Parse all Starling CSV files in the raw directory.

    Args:
        raw_dir: Path to data/raw directory
        output_path: Path to save intermediary CSV

    Returns:
        Combined DataFrame of all Starling transactions
    """
    starling_files = [
        ("starling_nathan.csv", "nathan"),
        ("starling_alex_2025-09_2025-12.csv", "alex"),
        ("starling_alex_2026-01.csv", "alex"),
    ]

    dfs = []
    for filename, person in starling_files:
        filepath = raw_dir / filename
        if filepath.exists():
            df = parse_starling_file(filepath, person)
            dfs.append(df)
            print(f"Parsed {filename}: {len(df)} transactions")

    combined = pd.concat(dfs, ignore_index=True)
    combined.to_csv(output_path, index=False)
    print(f"Saved {len(combined)} Starling transactions to {output_path}")

    return combined


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent
    raw_dir = project_root / "data" / "raw"
    output_path = project_root / "data" / "intermediary" / "starling_normalized.csv"

    parse_all_starling(raw_dir, output_path)
