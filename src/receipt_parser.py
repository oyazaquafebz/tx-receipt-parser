'''Parse Ethereum-style transaction receipts from JSON.

Only the fields needed for a compact gas and log summary are read:
transactionHash, blockNumber, status, gasUsed, and logs.
'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Iterable, Sequence


class ReceiptError(ValueError):
    '''Raised when a receipt document cannot be interpreted.'''


def parse_quantity(value: Any, field: str = 'quantity') -> int:
    '''Return an integer from a hex string, decimal string, or integer.'''
    if isinstance(value, bool):
        raise ReceiptError(f'{field} must not be boolean')
    if isinstance(value, int):
        if value < 0:
            raise ReceiptError(f'{field} must not be negative')
        return value
    if isinstance(value, str):
        text = value.strip()
        if not text:
            raise ReceiptError(f'{field} must not be empty')
        try:
            if text.lower().startswith('0x'):
                return int(text, 16)
            return int(text, 10)
        except ValueError as exc:
            raise ReceiptError(f'{field} is not a valid quantity: {value!r}') from exc
    raise ReceiptError(f'{field} has unsupported type: {type(value).__name__}')


def normalize_status(value: Any) -> bool:
    '''Map common receipt status values to a success boolean.'''
    if isinstance(value, bool):
        return value
    if isinstance(value, int):
        if value in (0, 1):
            return bool(value)
        raise ReceiptError(f'status integer must be 0 or 1: {value!r}')
    if isinstance(value, str):
        text = value.strip().lower()
        if text in {'0x0', '0', 'false', 'failed', 'failure'}:
            return False
        if text in {'0x1', '1', 'true', 'success', 'succeeded'}:
            return True
    raise ReceiptError(f'status is not recognised: {value!r}')


def receipt_logs(receipt: dict[str, Any]) -> list[Any]:
    '''Return the logs array for a receipt, treating missing logs as empty.'''
    logs = receipt.get('logs', [])
    if logs is None:
        return []
    if not isinstance(logs, list):
        raise ReceiptError('logs must be an array')
    return logs


def summarize_receipt(receipt: dict[str, Any]) -> dict[str, Any]:
    '''Build a compact summary for one receipt object.'''
    if not isinstance(receipt, dict):
        raise ReceiptError('each receipt must be an object')
    tx_hash = (
        receipt.get('transactionHash')
        or receipt.get('transaction_hash')
        or receipt.get('hash')
    )
    if not isinstance(tx_hash, str) or not tx_hash.strip():
        raise ReceiptError('transactionHash must be a non-empty string')
    gas_used = parse_quantity(
        receipt.get('gasUsed', receipt.get('gas_used', 0)), 'gasUsed'
    )
    block_number = parse_quantity(
        receipt.get('blockNumber', receipt.get('block_number', 0)), 'blockNumber'
    )
    success = normalize_status(receipt.get('status', 1))
    logs = receipt_logs(receipt)
    return {
        'transaction_hash': tx_hash.strip(),
        'block_number': block_number,
        'gas_used': gas_used,
        'log_count': len(logs),
        'success': success,
    }


def load_receipts(path: str | Path) -> list[dict[str, Any]]:
    '''Load a receipt array or an object containing a receipts array.'''
    raw = json.loads(Path(path).read_text(encoding='utf-8'))
    if isinstance(raw, dict):
        raw = raw.get('receipts')
    if not isinstance(raw, list):
        raise ReceiptError(
            'receipt document must be a JSON array or contain a receipts array'
        )
    return raw


def filter_summaries(
    summaries: Iterable[dict[str, Any]], failed_only: bool = False
) -> list[dict[str, Any]]:
    '''Return summaries in input order, optionally keeping only failures.'''
    rows = list(summaries)
    if failed_only:
        rows = [row for row in rows if not row['success']]
    return rows


def format_summary(summary: dict[str, Any]) -> str:
    '''Format one summary as a single readable line.'''
    state = 'success' if summary['success'] else 'failed'
    tx = summary['transaction_hash']
    block = summary['block_number']
    gas = summary['gas_used']
    logs = summary['log_count']
    return f'tx={tx} block={block} gas={gas} logs={logs} status={state}'


def build_parser() -> argparse.ArgumentParser:
    '''Create the command line parser.'''
    parser = argparse.ArgumentParser(
        prog='receipt',
        description='Summarize gas used and log counts from transaction receipts.',
    )
    parser.add_argument(
        'path',
        help='JSON file containing a receipt array or an object with a receipts array',
    )
    parser.add_argument(
        '--failed-only',
        action='store_true',
        help='print only receipts whose status is not successful',
    )
    parser.add_argument(
        '--json',
        action='store_true',
        help='emit one JSON object per matching receipt',
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    '''Run the receipt CLI and return a process exit code.'''
    args = build_parser().parse_args(argv)
    try:
        receipts = load_receipts(args.path)
        summaries = [summarize_receipt(receipt) for receipt in receipts]
        selected = filter_summaries(summaries, failed_only=args.failed_only)
        if args.json:
            for summary in selected:
                print(json.dumps(summary, sort_keys=True))
        else:
            for summary in selected:
                print(format_summary(summary))
    except (OSError, json.JSONDecodeError, ReceiptError) as exc:
        print(f'receipt: {exc}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
