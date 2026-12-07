# Open Dev Toolkit

A collection of small, read-only command-line utilities for inspecting and transforming local development files. Requires Python 3.11 or newer. The toolkit uses Python's standard library and runs directly from a checkout.

**New to open source?** [Pick a good first issue](https://github.com/gohanlee/open-dev-toolkit/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22good%20first%20issue%22) or [ask for help getting started](https://github.com/gohanlee/open-dev-toolkit/discussions/25).

## Quick start

Clone this repository and run the commands from its root. On systems where the Python command is `python3` or `py -3`, substitute that command for `python`.

```sh
git clone https://github.com/gohanlee/open-dev-toolkit.git
cd open-dev-toolkit
python -m open_dev_toolkit --help
python -m unittest -v
```

### Windows PowerShell

Run these from the repository root, the `open-dev-toolkit` directory created by the clone above. `py -3` is the Windows Python launcher.

```powershell
py -3 --version
py -3 -m open_dev_toolkit csv-to-json "sample data\records.csv"
py -3 -m unittest -v
```

`py -3 --version` checks that the launcher can start Python 3. Save the sample from [CSV to JSON example](#csv-to-json-example) as `records.csv` inside a folder named `sample data`. Quote that path so the space stays in the filename. `py -3 -m unittest -v` runs the test suite with the same launcher.

| Command | Use it to | Example |
| --- | --- | --- |
| `json-format` | Pretty-print JSON with a configurable indent of 0–8 spaces | `python -m open_dev_toolkit json-format config.json --indent 4` |
| `csv-to-json` | Convert a CSV header and rows into an array of JSON objects | `python -m open_dev_toolkit csv-to-json records.csv` |
| `sha256` | Print the hexadecimal SHA-256 digest of a file | `python -m open_dev_toolkit sha256 release.zip` |
| `text-stats` | Count logical lines, whitespace-separated words, and Unicode characters | `python -m open_dev_toolkit text-stats notes.txt` |
| `line-endings` | Count LF, CRLF, and CR line endings in a file | `python -m open_dev_toolkit line-endings notes.txt` |

`json-format`, `csv-to-json`, and `text-stats` read UTF-8 text. Pass `-` as the filename to read from standard input. A UTF-8 byte-order mark at the start of a CSV file is accepted and dropped. Text counts include whitespace and normalize CRLF and CR line endings when reading files.

Commands print to standard output. Redirect output to a separate file when you want to keep the result. Exit codes are 0 for success, 1 for input or processing errors, and 2 for invalid command arguments. For malformed CSV quoting, `csv-to-json` reports the last physical line read on standard error.

## CSV to JSON example

Save this sample as `records.csv`.

```csv
id,nickname,note
007,,"red, blue"
```

Run `python -m open_dev_toolkit csv-to-json records.csv` to produce this JSON.

```json
[
  {
    "id": "007",
    "nickname": "",
    "note": "red, blue"
  }
]
```

The first row supplies the JSON keys. Header names must be unique and contain
at least one non-whitespace character. The command skips empty lines between
records. Each data row must have the same number of fields as the header.

Cell values stay strings, so `007` keeps its leading zeros and the empty cell
becomes `""`. The quoted comma stays inside the `note` value. Pass
`--delimiter ';'` for semicolon-separated input.

To export selected columns, repeat `--column` in the order you want. For the sample above, this writes `note` first and `id` second. Use exact header names. Unknown or repeated names produce an error.

```sh
python -m open_dev_toolkit csv-to-json records.csv --column note --column id
```

## Line endings example

Create a sample file with mixed line endings and inspect it.

```sh
printf 'a\r\nb\nc\rd\r\n' > mixed.txt
python -m open_dev_toolkit line-endings mixed.txt
```

```text
LF: 1
CRLF: 2
CR: 1
```

The command reads the file as bytes and leaves it unchanged. Each CRLF
sequence counts once in the CRLF total. LF and CR count standalone endings.

## Contributing

See [CONTRIBUTING.md](CONTRIBUTING.md) to pick a starter issue, run the tests, and open a pull request from your fork.

## License

[MIT](LICENSE)
