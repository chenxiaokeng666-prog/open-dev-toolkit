"""Exercise the CLI as a caller would."""

import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parent


def cli(*args, input_text=None):
    return subprocess.run(
        [sys.executable, "-m", "open_dev_toolkit", *map(str, args)],
        cwd=ROOT,
        input=input_text,
        capture_output=True,
        encoding="utf-8",
        env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        check=False,
    )


class CliTests(unittest.TestCase):
    def test_help_lists_commands(self):
        result = cli("--help")
        self.assertEqual(result.returncode, 0, result.stderr)
        for command in ("json-format", "csv-to-json", "sha256", "text-stats", "line-endings"):
            with self.subTest(command=command):
                self.assertIn(command, result.stdout)

    def test_subcommand_help_describes_command_and_file(self):
        cases = (
            (
                "json-format",
                "Pretty-print a JSON document to standard output.",
                "UTF-8 JSON file or - to read from standard input",
            ),
            (
                "csv-to-json",
                "Convert CSV rows to a JSON array of objects using column names as keys.",
                "UTF-8 CSV file with a header row or - to read from standard input",
            ),
            (
                "sha256",
                "Print the hexadecimal SHA-256 digest of a file.",
                "path to the file to read as bytes",
            ),
            (
                "text-stats",
                "Count lines, whitespace-separated words, and Unicode characters.",
                "UTF-8 text file or - to read from standard input",
            ),
        )
        for command, description, file_help in cases:
            with self.subTest(command=command):
                result = cli(command, "--help")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stderr, "")
                output = " ".join(result.stdout.split())
                self.assertIn(description, output)
                self.assertIn(f"FILE {file_help}", output)

    def test_json_format_respects_indent(self):
        result = cli("json-format", "-", "--indent", "4", input_text='{"ok":true}')
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, '{\n    "ok": true\n}\n')

    def test_json_format_rejects_malformed_json(self):
        result = cli("json-format", "-", input_text='{"ok":')
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("json-format", result.stderr)

    def test_json_format_rejects_nonfinite_numbers(self):
        result = cli("json-format", "-", input_text="[NaN]")
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")

    def test_json_format_rejects_invalid_indent(self):
        result = cli("json-format", "-", "--indent", "-1", input_text="{}")
        self.assertEqual(result.returncode, 2)
        self.assertIn("indent must be", result.stderr)

    def test_csv_conversion_preserves_strings_and_quoted_fields(self):
        source = 'name;code;note\nAva;007;"hello; world"\n'
        result = cli("csv-to-json", "-", "--delimiter", ";", input_text=source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            [{"name": "Ava", "code": "007", "note": "hello; world"}],
        )

    def test_csv_selects_columns_in_requested_order(self):
        source = "id,name,city\n1,Sam,Pune\n2,Riya,Mumbai\n"
        result = cli(
            "csv-to-json",
            "-",
            "--column", "city",
            "--column", "name",
            input_text=source,
        )

        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            json.loads(result.stdout),
            [
                {"city": "Pune", "name": "Sam"},
                {"city": "Mumbai", "name": "Riya"},
            ],
        )

    def test_csv_rejects_repeated_selected_columns(self):
        source = "id,name\n1,Sam\n"
        result = cli(
            "csv-to-json",
            "-",
            "--column", "name",
            "--column", "name",
            input_text=source,
        )

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("unique", result.stderr)

    def test_csv_rejects_unknown_selected_columns(self):
        source = "id,name\n1,Sam\n"
        result = cli(
            "csv-to-json",
            "-",
            "--column", "age",
            input_text=source,
        )

        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("Unknown CSV column", result.stderr)


    def test_csv_file_preserves_newlines_in_quoted_fields(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "table.csv"
            path.write_bytes(b'id,note\r\n1,"one\r\ntwo"\r\n')
            result = cli("csv-to-json", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [{"id": "1", "note": "one\r\ntwo"}])

    def test_csv_file_accepts_utf8_bom(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "table.csv"
            path.write_bytes(b"\xef\xbb\xbfname,code\nAva,007\n")
            result = cli("csv-to-json", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout), [{"name": "Ava", "code": "007"}])

    def test_csv_rejects_rows_with_wrong_number_of_fields(self):
        for row in ("a", "a,b,c"):
            with self.subTest(row=row):
                result = cli("csv-to-json", "-", input_text=f"first,second\n{row}\n")
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn("line 2", result.stderr)

    def test_csv_reports_physical_line_for_unterminated_quotes(self):
        cases = (
            (b'id,"note\r\ncontinued', 2),
            (b'id,note\r\n1,ok\r\n2,"unfinished\r\ncontinued', 4),
        )
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "malformed.csv"
            for source, line in cases:
                with self.subTest(line=line):
                    path.write_bytes(source)
                    result = cli("csv-to-json", path)
                    self.assertEqual(result.returncode, 1)
                    self.assertEqual(result.stdout, "")
                    self.assertIn(f"line {line}", result.stderr)

    def test_csv_rejects_duplicate_column_names(self):
        result = cli("csv-to-json", "-", input_text="name,name\nAva,Bo\n")
        self.assertEqual(result.returncode, 1)
        self.assertIn("unique", result.stderr)

    def test_csv_rejects_blank_column_names(self):
        samples = (
            ("", "name,\nAva,ok\n"),
            ("   ", "name,   \nAva,ok\n"),
        )
        for column_name, source in samples:
            with self.subTest(column_name=column_name):
                result = cli("csv-to-json", "-", input_text=source)
                self.assertEqual(result.returncode, 1)
                self.assertEqual(result.stdout, "")
                self.assertIn("nonblank", result.stderr)

    def test_sha256_matches_known_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "sample bytes.txt"
            path.write_bytes(b"abc")
            result = cli("sha256", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(
            result.stdout.strip(),
            "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
        )

    def test_missing_file_reports_error(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.txt"
            result = cli("sha256", path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("missing.txt", result.stderr)

    def test_text_stats_counts_unicode_and_unterminated_last_line(self):
        result = cli("text-stats", "-", input_text="café\nchat noir")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Lines: 2\nWords: 3\nCharacters: 14\n")

    def test_text_stats_normalizes_crlf_in_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "windows.txt"
            path.write_bytes(b"alpha beta\r\n\r\ngamma")
            result = cli("text-stats", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Lines: 3\nWords: 3\nCharacters: 17\n")

    def test_text_stats_rejects_invalid_utf8_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "invalid.txt"
            path.write_bytes(b"valid text\n\xff\n")
            result = cli("text-stats", path)
        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertEqual(result.stdout, "")
        self.assertTrue(result.stderr.startswith("text-stats:"), result.stderr)
        self.assertIn("utf-8", result.stderr.lower())
        self.assertIn("decode", result.stderr.lower())
        self.assertNotIn("Traceback", result.stderr)

    def test_text_stats_handles_empty_input(self):
        result = cli("text-stats", "-", input_text="")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "Lines: 0\nWords: 0\nCharacters: 0\n")

    def test_line_endings_counts_mixed_endings_without_changing_file(self):
        source = b"a\r\nb\nc\rd\r\n"
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "mixed.txt"
            path.write_bytes(source)
            result = cli("line-endings", path)
            self.assertEqual(path.read_bytes(), source)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "LF: 1\nCRLF: 2\nCR: 1\n")

    def test_line_endings_counts_zero_for_unterminated_text(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unterminated.txt"
            path.write_bytes(b"abc")
            result = cli("line-endings", path)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout, "LF: 0\nCRLF: 0\nCR: 0\n")

    def test_line_endings_reports_missing_file(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "missing.txt"
            result = cli("line-endings", path)
        self.assertEqual(result.returncode, 1)
        self.assertEqual(result.stdout, "")
        self.assertIn("line-endings:", result.stderr)
        self.assertIn("missing.txt", result.stderr)
