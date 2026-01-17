"""Merge Starling and M-PESA data into final consolidated CSV."""

import pandas as pd
from pathlib import Path


def merge_all_sources(intermediary_dir: Path, output_path: Path) -> pd.DataFrame:
    """Merge all intermediary CSVs into final consolidated output.

    Args:
        intermediary_dir: Path to data/intermediary directory
        output_path: Path to save final consolidated CSV

    Returns:
        Combined DataFrame of all transactions
    """
    dfs = []

    # Load Starling data
    starling_path = intermediary_dir / "starling_normalized.csv"
    if starling_path.exists():
        starling_df = pd.read_csv(starling_path)
        dfs.append(starling_df)
        print(f"Loaded {len(starling_df)} Starling transactions")

    # Load M-PESA data
    for person in ["alex", "nathan"]:
        mpesa_path = intermediary_dir / f"mpesa_parsed_{person}.csv"
        if mpesa_path.exists():
            mpesa_df = pd.read_csv(mpesa_path)
            dfs.append(mpesa_df)
            print(f"Loaded {len(mpesa_df)} M-PESA transactions for {person}")

    if not dfs:
        print("No data found to merge!")
        return pd.DataFrame()

    # Combine all dataframes
    combined = pd.concat(dfs, ignore_index=True)

    # Sort by date
    combined = combined.sort_values("date").reset_index(drop=True)

    # Save to output
    combined.to_csv(output_path, index=False)
    print(f"\nSaved {len(combined)} total transactions to {output_path}")

    # Print summary
    print("\n=== Summary ===")
    print(f"Total transactions: {len(combined)}")
    print(f"\nBy person:")
    print(combined.groupby("person").size())
    print(f"\nBy currency:")
    print(combined.groupby("currency").size())
    print(f"\nBy direction:")
    print(combined.groupby("direction").size())
    print(f"\nBy source:")
    print(combined.groupby("source").size())

    return combined


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent
    intermediary_dir = project_root / "data" / "intermediary"
    output_path = project_root / "data" / "processed" / "consolidated_expenses.csv"

    merge_all_sources(intermediary_dir, output_path)
