# tx-receipt-parser

Reads Ethereum-style transaction receipts from JSON and prints gas used, block number, log count, and status. The parser is read-only and uses only the Python standard library.

## Quick start

```sh
python -m src.receipt_parser examples/receipts.json --failed-only
```

Sample output:

```text
tx=0x7b3c1e block=4773 gas=500000 logs=3 status=failed
```

## Flags

| Flag | Argument | Effect |
| --- | --- | --- |
| `path` | JSON file | Receipt array or object with a `receipts` array. |
| `--failed-only` | none | Keep receipts with status `0x0`, `false`, or `failed`. |
| `--json` | none | Print one JSON object per selected receipt. |
| `--help` | none | Show argument help and exit 0. |

Exit codes:
- `0`: input parsed and selected receipts printed.
- `1`: file, JSON, or receipt field error.
- `2`: argument error reported by argparse.

## Input shape

```json
{
  "receipts": [
    {
      "transactionHash": "0xabc",
      "blockNumber": "0x10",
      "status": "0x1",
      "gasUsed": "0x5208",
      "logs": []
    }
  ]
}
```

Hex quantities may be prefixed with `0x`; decimal strings and integers are also accepted. Missing `logs` is treated as an empty list. A missing `status` defaults to success.

## Output

Default output is one line per selected receipt:

```text
tx=0xabc block=16 gas=21000 logs=0 status=success
```

With `--json`, each line is a JSON object with `transaction_hash`, `block_number`, `gas_used`, `log_count`, and `success`.

## Tests

```sh
python -m unittest discover -s tests -v
```

The tests cover hex and decimal quantities, status normalization, failed-only filtering, wrapper input, and CLI exit behavior.
