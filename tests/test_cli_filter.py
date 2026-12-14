import contextlib
import io
import json
import tempfile
import unittest
from pathlib import Path

from src.receipt_parser import main


class FailedOnlyEmptyTest(unittest.TestCase):
    def test_no_failed_receipts_prints_nothing(self):
        payload = {
            'receipts': [
                {
                    'transactionHash': '0x1',
                    'blockNumber': '0x1',
                    'status': '0x1',
                    'gasUsed': '0x1',
                    'logs': [],
                }
            ]
        }
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'receipts.json'
            path.write_text(json.dumps(payload), encoding='utf-8')
            output = io.StringIO()
            with contextlib.redirect_stdout(output):
                code = main([str(path), '--failed-only'])
        self.assertEqual(code, 0)
        self.assertEqual(output.getvalue(), '')


if __name__ == '__main__':
    unittest.main()
