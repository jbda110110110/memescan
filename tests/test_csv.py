import csv
import io
import unittest
from contextlib import redirect_stdout
from memescan.cli import _emit, build_parser, csv_row


class CsvTest(unittest.TestCase):
    def test_formats(self):
        for cmd in (['scan'], ['token', 'sample']):
            for flags, expected in [([], 'table'), (['--json'], 'json'),
                                    (['--format', 'csv'], 'csv'), (['--format','json'], 'json')]:
                self.assertEqual(build_parser().parse_args(cmd + flags).format, expected)

    def test_rows(self):
        pair = dict(base_name='a\r,"b"\nc', flags=['x'], price_usd=None, buys_24h=0)
        self.assertEqual(csv_row(pair)['flags'], '["x"]')
        for data in ([], [pair]):
            buf = io.StringIO()
            with redirect_stdout(buf):
                _emit(data, 'csv')
            reader = csv.DictReader(io.StringIO(buf.getvalue()))
            self.assertIn('flags', reader.fieldnames)
            rows = list(reader)
            self.assertEqual(len(rows), len(data))
            if data:
                self.assertEqual(rows[0]['price_usd'], '')
                self.assertEqual(rows[0]['buys_24h'], '0')
                self.assertEqual(rows[0]['base_name'], pair['base_name'])

    def test_token_export_matches_json(self):
        import json
        from unittest.mock import patch
        from memescan.cli import main
        outputs = []
        with patch("memescan.cli.pairs_for_tokens", return_value=[{"baseToken": {"symbol": "試験"}}]):
            for options in (["--json"], ["--format", "json"], ["--format", "csv"]):
                with redirect_stdout(io.StringIO()) as buf:
                    self.assertEqual(main(["token", "sample"] + options), 0)
                    outputs.append(buf.getvalue())
        self.assertEqual(outputs[0], outputs[1])
        row, = csv.DictReader(io.StringIO(outputs[2]))
        ref, = json.loads(outputs[0])
        self.assertEqual(list(row), list(ref))
        self.assertEqual(row["base_symbol"], "試験")
        self.assertEqual(json.loads(row["flags"]), ref["flags"])

    def test_scan_csv_matches_json(self):
        import json
        from unittest.mock import patch
        from memescan.cli import main

        name = '試験, "sample"\r\nnext'
        raw = {"chainId": "base", "baseToken": {"address": "sample", "name": name}}
        with patch("memescan.cli.latest_token_addresses", return_value=[("base", "sample")]), \
             patch("memescan.cli.pairs_for_tokens", return_value=[raw]):
            outputs = []
            for fmt in ("json", "csv"):
                buf = io.StringIO()
                with redirect_stdout(buf):
                    self.assertEqual(main(["scan", "--format", fmt]), 0)
                outputs.append(buf.getvalue())
        ref, = json.loads(outputs[0])
        row, = csv.DictReader(io.StringIO(outputs[1], newline=""))
        self.assertEqual(list(row), list(ref))
        self.assertEqual(row["base_name"], name)
        self.assertEqual(row["price_usd"], "")
        self.assertEqual(json.loads(row["flags"]), ref["flags"])

    def test_spreadsheet_text_is_distinct_from_numbers(self):
        pair = {"name": " +Sample", "symbol": "@Sample", "delta": -2, "price": None}
        row = csv_row(pair)
        self.assertEqual(row["name"], "' +Sample")
        self.assertEqual(row["symbol"], "'@Sample")
        self.assertEqual(row["delta"], -2)
        self.assertIsNone(row["price"])
        self.assertEqual(pair["symbol"], "@Sample")
