from __future__ import annotations

import io
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from tests.helpers import create_docx
from word_to_mermaid import main, parse_args


class TestCLI(unittest.TestCase):
    def test_missing_required_args_exits_2(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as ctx:
                parse_args([])
            self.assertEqual(ctx.exception.code, 2)

    def test_mutually_exclusive_args_exits_2(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            with self.assertRaises(SystemExit) as ctx:
                parse_args(["--input", "doc.docx", "--input-glob", "*.docx"])
            self.assertEqual(ctx.exception.code, 2)

    def test_cli_missing_input_file_returns_1(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = main(["--input", "non_existent_file.docx"])
        self.assertEqual(code, 1)
        self.assertIn("Error: Input file not found", stderr.getvalue())

    def test_cli_non_docx_file_returns_1(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            txt_file = Path(tmp) / "input.txt"
            txt_file.write_text("not a docx", encoding="utf-8")
            stderr = io.StringIO()
            with redirect_stderr(stderr):
                code = main(["--input", str(txt_file)])
            self.assertEqual(code, 1)
            self.assertIn("Error: Input must be a .docx file", stderr.getvalue())

    def test_cli_no_files_matched_glob_returns_1(self) -> None:
        stderr = io.StringIO()
        with redirect_stderr(stderr):
            code = main(["--input-glob", "non_existent_dir_12345/**/*.docx"])
        self.assertEqual(code, 1)
        self.assertIn("Error: No files matched", stderr.getvalue())

    def test_cli_successful_single_file_conversion_returns_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "cli_sample.docx"
            create_docx(
                doc_path,
                [
                    ("CLI Doc", "Heading1"),
                    ("Diagram A", "Heading2"),
                    ("flowchart TD\nA --> B", "Normal"),
                ],
            )
            out_dir = Path(tmp) / "out"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(["--input", str(doc_path), "--output-dir", str(out_dir), "--html"])
            self.assertEqual(code, 0)
            self.assertTrue((out_dir / "cli_sample" / "diagram_a.mmd").is_file())
            self.assertTrue((out_dir / "cli_sample" / "index.html").is_file())

    def test_cli_successful_glob_conversion_returns_0(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc1 = Path(tmp) / "doc1.docx"
            doc2 = Path(tmp) / "doc2.docx"
            for doc in [doc1, doc2]:
                create_docx(
                    doc,
                    [
                        ("Doc Title", "Heading1"),
                        ("Flow", "Heading2"),
                        ("flowchart TD\n1 --> 2", "Normal"),
                    ],
                )
            out_dir = Path(tmp) / "out"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(["--input-glob", f"{tmp}/*.docx", "--output-dir", str(out_dir)])
            self.assertEqual(code, 0)
            self.assertTrue((out_dir / "doc1" / "flow.mmd").is_file())
            self.assertTrue((out_dir / "doc2" / "flow.mmd").is_file())

    def test_cli_offline_flag(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "offline_sample.docx"
            create_docx(
                doc_path,
                [
                    ("Doc Title", "Heading1"),
                    ("Flow", "Heading2"),
                    ("flowchart TD\n1 --> 2", "Normal"),
                ],
            )
            out_dir = Path(tmp) / "out"
            stdout = io.StringIO()
            with redirect_stdout(stdout):
                code = main(["--input", str(doc_path), "--output-dir", str(out_dir), "--html", "--offline"])
            self.assertEqual(code, 0)
            html_text = (out_dir / "offline_sample" / "index.html").read_text(encoding="utf-8")
            self.assertIn("var __esbuild_esm_mermaid_nm;", html_text)


if __name__ == "__main__":
    unittest.main()

