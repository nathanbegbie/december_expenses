# Holiday Expenditure

## Purpose

The purpose of this repo is to:

- consolidate the expenditure across 2 platforms and 2 people
  - platforms
    - mpesa expenditure in KSH
    - bank expenditure in GBP
  - people
    - nathan
    - alex

## Goal

The end result of this should be a CSV in which all outgoings are tabulated with

- person (nathan or alex)
- currency
- amount
- ingoing or outgoing
- date
- description (i.e. to determine what was spent)
- vendor (who the money was paid to or received from)

## Data 

### Structure:

There are 3 directories within the `data` directory

- `data/raw`: this is where the original documents are stored
- `data/intermediary`: used for when data are not in the final format, but have had some processing
- `data/processed`: the final CSV with the appropriate data format.

### Formats:

- data can be found in `data/raw`
- there are text files with sms messages that summarise the mpesa transactions
- there are CSVs which contain the 

## Open Questions

- how to handle the slightly different formats of the mpesa text files
- what data to include/exclude from the mpesa messages
