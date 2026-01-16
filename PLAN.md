# Implementation Plan: Holiday Expenditure Consolidation

## Data Overview

### Raw Data Files

| File | Size | Lines | Person | Description |
|------|------|-------|--------|-------------|
| `mpesa_messages_alex.txt` | 7.2 KB | 35 | Alex | M-PESA SMS messages |
| `mpesa_messages_nathan.txt` | 20.3 KB | 85 | Nathan | M-PESA SMS messages |
| `starling_nathan.csv` | 9.5 KB | 109 | Nathan | Bank statement Dec 2025 - Jan 2026 |
| `starling_alex_2025-09_2025-12.csv` | 19.7 KB | 234 | Alex | Bank statement Sep - Dec 2025 |
| `starling_alex_2026-01.csv` | 709 B | 8 | Alex | Bank statement Jan 2026 |

### Data Formats

#### 1. Starling Bank CSV (GBP)
- **Format**: Standard CSV with headers
- **Columns**: `Date`, `Counter Party`, `Reference`, `Type`, `Amount (GBP)`, `Balance (GBP)`, `Spending Category`, `Notes`
- **Date format**: `DD/MM/YYYY`
- **Amount**: Negative for outgoing, positive for incoming

#### 2. M-PESA SMS Messages (KSH)
- **Format**: Plain text, one message per line
- **Person**: Determined by filename (`alex` or `nathan`)
- **Transaction ID**: Each message starts with a unique ID (e.g., `TLA1P0QBK9`)

**M-PESA Message Types:**
- Sent to person/business/paybill
- Paid to merchant (till)
- Received from person (local or international)
- Balance checks (ignore)
- Insufficient funds (ignore)
- System messages (ignore)
- Reversals

---

## Target Output Schema

| Column | Description | Example |
|--------|-------------|---------|
| `date` | Transaction date | `2025-12-10` |
| `person` | Who made the transaction | `nathan` or `alex` |
| `currency` | Transaction currency | `KSH` or `GBP` |
| `amount` | Absolute amount | `1000.00` |
| `direction` | Money flow | `outgoing` or `incoming` |
| `description` | What was purchased/reason | `Data bundles` |
| `vendor` | Recipient/sender | `SAFARICOM POSTPAID BUNDLES` |
| `source` | Original data source | `mpesa` or `starling` |
| `transaction_id` | Unique identifier | `TLA1P0QBK9` or Starling reference |

---

## Implementation Steps

### Phase 1: Parse Starling Bank CSVs

1. **Read Starling CSV files** with person derived from filename
2. **Transform columns**:
   - `Date` -> `date` (convert to `YYYY-MM-DD`)
   - `Counter Party` -> `vendor`
   - `Amount (GBP)` -> `amount` (absolute value) + `direction`
   - `Spending Category` + `Reference` -> `description`
   - `Reference` -> `transaction_id`
3. **Add columns**: `person` (from filename), `currency=GBP`, `source=starling`

### Phase 2: Parse M-PESA Messages with LLM

1. **Read each M-PESA file** line by line
2. **For each line**, call `ollama` with `gemma3:27b` to extract:
   - Transaction ID (or null if not a transaction)
   - Amount in KSH
   - Direction (incoming/outgoing)
   - Vendor/recipient name
   - Date
   - Description (inferred from context)
3. **Filter out** messages where the LLM returns null/no transaction
4. **Add columns**: `person` (from filename), `currency=KSH`, `source=mpesa`

**LLM Prompt Strategy:**
- Provide structured JSON output format
- Ask LLM to return `null` for non-transaction messages
- Include examples of expected output

### Phase 3: Merge and Export

1. **Concatenate** Starling and M-PESA dataframes
2. **Sort by date**
3. **Write to** `data/processed/consolidated_expenses.csv`

---

## Decisions Made

- **Include all transactions** - no date range filtering
- **Ignore M-PESA transaction fees** - only track the principal amount
- **Include all expense types** - no filtering by category (data bundles, personal, etc.)

---

## Technical Stack

- **Python** managed via `uv`
- **pandas** for data manipulation
- **ollama** with `gemma3:27b` for M-PESA message extraction
- **git** for version control with clear commit messages

---

## File Structure After Implementation

```
december_expenses/
├── data/
│   ├── raw/                          # Original files
│   │   ├── mpesa_messages_alex.txt
│   │   ├── mpesa_messages_nathan.txt
│   │   ├── starling_nathan.csv
│   │   ├── starling_alex_2025-09_2025-12.csv
│   │   └── starling_alex_2026-01.csv
│   ├── intermediary/
│   │   ├── mpesa_parsed_alex.csv
│   │   ├── mpesa_parsed_nathan.csv
│   │   └── starling_normalized.csv
│   └── processed/
│       └── consolidated_expenses.csv
├── src/
│   ├── parse_starling.py
│   ├── parse_mpesa.py
│   └── merge_data.py
├── main.py
├── pyproject.toml
└── PLAN.md
```
