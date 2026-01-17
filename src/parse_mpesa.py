"""Parse M-PESA SMS messages using LLM extraction with resume capability."""

import hashlib
import json
import pandas as pd
from pathlib import Path
from ollama import chat


SYSTEM_PROMPT = """You are a data extraction assistant. Extract transaction details from M-PESA SMS messages.

For each message, extract the following fields as JSON:
- transaction_id: The code at the start of the message (e.g., "TLA1P0QBK9")
- amount: The amount in KSH as a number (no commas)
- direction: "outgoing" if money was sent/paid, "incoming" if money was received
- vendor: The name of the recipient or sender
- date: The date in YYYY-MM-DD format
- description: A brief description of the transaction type

If the message is NOT a transaction (e.g., balance check, insufficient funds, system message), return:
{"transaction_id": null}

Return ONLY valid JSON, no other text."""

EXAMPLE_MESSAGES = """Examples:

Message: "TLA9C0GISE Confirmed. Ksh100.00 paid to LAVINGTON MALL. on 10/12/25 at 10:53 AM.New M-PESA balance is Ksh2,111.00."
Response: {"transaction_id": "TLA9C0GISE", "amount": 100.00, "direction": "outgoing", "vendor": "LAVINGTON MALL", "date": "2025-12-10", "description": "Payment to merchant"}

Message: "TLA9C0GX9Z confirmed. You have received Ksh34,097.00 from Nathan John Klopper Begbie in GBR via sent from NALA on 10/12/25 at 1:22 PM."
Response: {"transaction_id": "TLA9C0GX9Z", "amount": 34097.00, "direction": "incoming", "vendor": "Nathan John Klopper Begbie", "date": "2025-12-10", "description": "International transfer received"}

Message: "TLB9C0KJW4 Confirmed. Ksh13,000.00 sent to SAMUEL NYOKABI 0716243350 on 11/12/25 at 1:49 PM."
Response: {"transaction_id": "TLB9C0KJW4", "amount": 13000.00, "direction": "outgoing", "vendor": "SAMUEL NYOKABI", "date": "2025-12-11", "description": "Sent to person"}

Message: "TLA9C0H64G Confirmed. Ksh1,450.00 sent to ZUKU for account 01057140 on 10/12/25 at 2:26 PM"
Response: {"transaction_id": "TLA9C0H64G", "amount": 1450.00, "direction": "outgoing", "vendor": "ZUKU", "date": "2025-12-10", "description": "Bill payment"}

Message: "Confirmed. Your account balance was: M-PESA Account : Ksh3,211.00 on 10/12/25"
Response: {"transaction_id": null}

Message: "Insufficient funds in your M-PESA account for this transaction"
Response: {"transaction_id": null}

Message: "UAFM6H0CIU confirmed. Reversal of transaction UAFM63XC3Z has been successfully reversed on 15/1/26 at 9:37 PM and Ksh350.00 is debited from your M-PESA account."
Response: {"transaction_id": "UAFM6H0CIU", "amount": 350.00, "direction": "outgoing", "vendor": "REVERSAL", "date": "2026-01-15", "description": "Transaction reversal"}"""


def get_message_hash(message: str) -> str:
    """Generate a short hash for a message to use as filename."""
    return hashlib.md5(message.encode()).hexdigest()[:12]


def extract_transaction(message: str) -> dict | None:
    """Extract transaction details from a single M-PESA message using LLM.

    Args:
        message: The SMS message text

    Returns:
        Dictionary with transaction details, or None if not a transaction
    """
    response = chat(
        model="gemma3:27b",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT + "\n\n" + EXAMPLE_MESSAGES},
            {"role": "user", "content": f"Message: \"{message}\"\nResponse:"}
        ],
        options={"temperature": 0}
    )

    response_text = response.message.content.strip()

    # Try to extract JSON from response
    try:
        if "{" in response_text:
            json_start = response_text.index("{")
            json_end = response_text.rindex("}") + 1
            json_str = response_text[json_start:json_end]
            data = json.loads(json_str)
        else:
            return None

        if data.get("transaction_id") is None:
            return None

        return data
    except (json.JSONDecodeError, ValueError) as e:
        print(f"Failed to parse response: {response_text[:100]}... Error: {e}")
        return None


def process_mpesa_messages(raw_dir: Path, intermediary_dir: Path) -> None:
    """Process M-PESA messages with resume capability.

    Writes one JSON file per message to intermediary/mpesa_json/{person}/.
    Skips messages that already have a JSON file.

    Args:
        raw_dir: Path to data/raw directory
        intermediary_dir: Path to data/intermediary directory
    """
    mpesa_files = [
        ("mpesa_messages_alex.txt", "alex"),
        ("mpesa_messages_nathan.txt", "nathan"),
    ]

    for filename, person in mpesa_files:
        filepath = raw_dir / filename
        if not filepath.exists():
            continue

        # Create output directory for this person's JSON files
        json_dir = intermediary_dir / "mpesa_json" / person
        json_dir.mkdir(parents=True, exist_ok=True)

        # Read all messages
        with open(filepath) as f:
            messages = [line.strip() for line in f if line.strip()]

        print(f"Processing {filename} ({len(messages)} messages)...")

        processed = 0
        skipped = 0

        for i, message in enumerate(messages):
            msg_hash = get_message_hash(message)
            json_path = json_dir / f"{msg_hash}.json"

            # Skip if already processed
            if json_path.exists():
                skipped += 1
                continue

            print(f"  [{i+1}/{len(messages)}] Processing...", end="\r")

            result = extract_transaction(message)

            # Save result (including null results to avoid reprocessing)
            output = {
                "message": message,
                "person": person,
                "result": result
            }
            with open(json_path, "w") as f:
                json.dump(output, f, indent=2)

            processed += 1

        print(f"  Processed: {processed}, Skipped (already done): {skipped}")


def collect_mpesa_results(intermediary_dir: Path) -> pd.DataFrame:
    """Collect all processed M-PESA JSON files into a DataFrame.

    Args:
        intermediary_dir: Path to data/intermediary directory

    Returns:
        DataFrame with all M-PESA transactions
    """
    json_dir = intermediary_dir / "mpesa_json"
    if not json_dir.exists():
        print("No M-PESA JSON files found. Run process_mpesa_messages first.")
        return pd.DataFrame()

    transactions = []

    for person_dir in json_dir.iterdir():
        if not person_dir.is_dir():
            continue

        person = person_dir.name

        for json_file in person_dir.glob("*.json"):
            with open(json_file) as f:
                data = json.load(f)

            result = data.get("result")
            if result and result.get("transaction_id"):
                result["person"] = person
                result["currency"] = "KSH"
                result["source"] = "mpesa"
                transactions.append(result)

    if not transactions:
        return pd.DataFrame()

    df = pd.DataFrame(transactions)

    # Ensure correct column order
    columns = ["date", "person", "currency", "amount", "direction", "description", "vendor", "source", "transaction_id"]
    df = df[columns]

    return df


def save_mpesa_csv(intermediary_dir: Path) -> None:
    """Collect JSON results and save as CSV files.

    Args:
        intermediary_dir: Path to data/intermediary directory
    """
    df = collect_mpesa_results(intermediary_dir)

    if df.empty:
        print("No transactions to save.")
        return

    # Save per-person CSVs
    for person in df["person"].unique():
        person_df = df[df["person"] == person]
        output_path = intermediary_dir / f"mpesa_parsed_{person}.csv"
        person_df.to_csv(output_path, index=False)
        print(f"Saved {len(person_df)} transactions to {output_path}")

    print(f"Total M-PESA transactions: {len(df)}")


if __name__ == "__main__":
    project_root = Path(__file__).parent.parent
    raw_dir = project_root / "data" / "raw"
    intermediary_dir = project_root / "data" / "intermediary"

    # Step 1: Process messages (with resume)
    process_mpesa_messages(raw_dir, intermediary_dir)

    # Step 2: Collect results into CSV
    save_mpesa_csv(intermediary_dir)
