import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.receipt_parser import (
    ReceiptError,
    build_parser,
    filter_summaries,
    format_summary,
    load_receipts,
    main,
    normalize_status,
    parse_quantity,
    summarize_receipt,
)


class QuantityTests(unittest.TestCase):
    def test_hex_quantity(self):
        self.assertEqual(parse_quantity('0x5208'), 21000)

    def test_decimal_quantity(self):
        self.assertEqual(parse_quantity('21000'), 21000)

    def test_integer_quantity(self):
        self.assertEqual(parse_quantity(7), 7)

    def test_boolean_is_rejected(self):
        with self.assertRaises(ReceiptError):
            parse_quantity(True)

    def test_bad_text_is_rejected(self):
        with self.assertRaises(ReceiptError):
            parse_quantity('not-a-number')


class StatusTests(unittest.TestCase):
    def test_hex_success(self):
        self.assertTrue(normalize_status('0x1'))

    def test_hex_failure(self):
        self.assertFalse(normalize_status('0x0'))

    def test_named_failure(self):
        self.assertFalse(normalize_status('failed'))

    def test_unknown_status_is_rejected(self):
        with self.assertRaises(ReceiptError):
            normalize_status('maybe')


class SummaryTests(unittest.TestCase):
    def test_summary_counts_logs(self):
        receipt = {
            'transactionHash': '0xabc',
            'blockNumber': '0x10',
            'status': '0x0',
            'gasUsed': '0x5208',
            'logs': [{}, {}],
        }
        summary = summarize_receipt(receipt)
        self.assertEqual(summary['gas_used'], 21000)
        self.assertEqual(summary['log_count'], 2)
        self.assertFalse(summary['success'])

    def test_missing_logs_is_empty(self):
        summary = summarize_receipt({'transactionHash': '0xdef', 'gasUsed': 1})
        self.assertEqual(summary['log_count'], 0)
        self.assertTrue(summary['success'])

    def test_missing_hash_is_rejected(self):
        with self.assertRaises(ReceiptError):
            summarize_receipt({'gasUsed': 1})


class LoadAndFilterTests(unittest.TestCase):
    def write_json(self, payload):
        handle = tempfile.NamedTemporaryFile('w', suffix='.json', delete=False)
        with handle:
            json.dump(payload, handle)
        self.addCleanup(Path(handle.name).unlink)
        return handle.name

    def test_loads_wrapper_object(self):
        path = self.write_json({'receipts': [{'transactionHash': '0x1'}]})
        self.assertEqual(len(load_receipts(path)), 1)

    def test_loads_plain_array(self):
        path = self.write_json([{'transactionHash': '0x1'}])
        self.assertEqual(len(load_receipts(path)), 1)

    def test_filter_keeps_failures(self):
        rows = [
            {'success': True, 'transaction_hash': '0x1'},
            {'success': False, 'transaction_hash': '0x2'},
        ]
        selected = filter_summaries(rows, True)
        self.assertEqual([row['transaction_hash'] for row in selected], ['0x2'])

    def test_format_summary(self):
        line = format_summary({
            'transaction_hash': '0x1',
            'block_number': 2,
            'gas_used': 3,
            'log_count': 4,
            'success': True,
        })
        self.assertIn('gas=3', line)
        self.assertIn('status=success', line)


class CliTests(unittest.TestCase):
    def test_failed_only_cli(self):
        payload = {
            'receipts': [
                {'transactionHash': '0x1', 'status': '0x1', 'gasUsed': '0x1'},
                {'transactionHash': '0x2', 'status': '0x0', 'gasUsed': '0x2'},
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(payload), encoding='utf-8')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertIn('tx=0x2', output.getvalue())
        self.assertNotIn('tx=0x1', output.getvalue())

    def test_missing_file_returns_one(self):
        output = io.StringIO()
        with contextlib.redirect_stderr(output):
            code = main(['does-not-exist.json'])
        self.assertEqual(code, 1)
        self.assertIn('receipt:', output.getvalue())

    def test_parser_has_failed_flag(self):
        args = build_parser().parse_args(['file.json', '--failed-only'])
        self.assertTrue(args.failed_only)


if __name__ == '__main__':
    unittest.main()
