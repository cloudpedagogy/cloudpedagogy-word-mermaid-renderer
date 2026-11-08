from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.helpers import create_docx
from word_to_mermaid import convert_one, extract_mermaid_diagrams


class TestValidation(unittest.TestCase):
    def test_missing_input_file(self) -> None:
        with self.assertRaises(ValueError):
            extract_mermaid_diagrams(Path("non_existent_file.docx"))

    def test_corrupt_or_empty_docx_file(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            empty_file = Path(tmp) / "empty.docx"
            empty_file.write_bytes(b"")
            with self.assertRaises(ValueError) as ctx:
                extract_mermaid_diagrams(empty_file)
            self.assertIn("Failed to read Word document", str(ctx.exception))

            corrupt_file = Path(tmp) / "corrupt.docx"
            corrupt_file.write_bytes(b"PK\x03\x04not a valid zip")
            with self.assertRaises(ValueError) as ctx:
                extract_mermaid_diagrams(corrupt_file)
            self.assertIn("Failed to read Word document", str(ctx.exception))

    def test_document_with_no_headings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "no_headings.docx"
            create_docx(
                doc_path,
                [
                    ("Just some plain text paragraph 1", "Normal"),
                    ("flowchart TD\nA --> B", "Normal"),
                ],
            )
            with self.assertRaises(ValueError) as ctx:
                extract_mermaid_diagrams(doc_path)
            self.assertIn("No headings found", str(ctx.exception))

    def test_document_with_heading1_but_no_heading2(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "only_heading1.docx"
            create_docx(
                doc_path,
                [
                    ("Main Document Title", "Heading1"),
                    ("Introductory explanation", "Normal"),
                ],
            )
            with self.assertRaises(ValueError) as ctx:
                extract_mermaid_diagrams(doc_path)
            self.assertIn("No Heading 2 diagram sections found", str(ctx.exception))

    def test_no_overwrite_raises_file_exists_error(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "sample.docx"
            create_docx(
                doc_path,
                [
                    ("Doc Title", "Heading1"),
                    ("Diagram 1", "Heading2"),
                    ("flowchart TD\nA --> B", "Normal"),
                ],
            )
            out_dir = Path(tmp) / "out"
            # First conversion succeeds
            convert_one(doc_path, out_dir, make_html=True, overwrite=True)

            # Second conversion with overwrite=False fails with FileExistsError
            with self.assertRaises(FileExistsError):
                convert_one(doc_path, out_dir, make_html=True, overwrite=False)


if __name__ == "__main__":
    unittest.main()

