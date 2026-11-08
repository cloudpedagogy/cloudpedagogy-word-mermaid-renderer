from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.helpers import create_docx
from word_to_mermaid import convert_one, extract_mermaid_diagrams


class TestSlugCollision(unittest.TestCase):
    def test_duplicate_diagram_titles_receive_deterministic_suffixes(self) -> None:
        """Diagrams with duplicate titles should receive unique filenames with _2, _3 suffixes."""
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "duplicate_titles.docx"
            create_docx(
                doc_path,
                [
                    ("System Architecture", "Heading1"),
                    ("Workflow Step", "Heading2"),
                    ("flowchart TD\nA --> B", "Normal"),
                    ("Workflow Step", "Heading2"),
                    ("flowchart TD\nC --> D", "Normal"),
                    ("Workflow Step", "Heading2"),
                    ("flowchart TD\nE --> F", "Normal"),
                ],
            )

            out_dir = Path(tmp) / "output"
            convert_one(doc_path, out_dir, make_html=True, overwrite=True)

            target_dir = out_dir / "duplicate_titles"
            self.assertTrue((target_dir / "workflow_step.mmd").is_file())
            self.assertTrue((target_dir / "workflow_step_2.mmd").is_file())
            self.assertTrue((target_dir / "workflow_step_3.mmd").is_file())

            self.assertIn("A --> B", (target_dir / "workflow_step.mmd").read_text(encoding="utf-8"))
            self.assertIn("C --> D", (target_dir / "workflow_step_2.mmd").read_text(encoding="utf-8"))
            self.assertIn("E --> F", (target_dir / "workflow_step_3.mmd").read_text(encoding="utf-8"))

            # In the generated HTML, all original titles must be preserved in order
            html_content = (target_dir / "index.html").read_text(encoding="utf-8")
            self.assertEqual(html_content.count("<h2>Workflow Step</h2>"), 3)

    def test_equivalent_slug_titles_receive_deterministic_suffixes(self) -> None:
        """Titles that slugify to the same identifier (e.g. punctuation differences) receive suffixes."""
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "equivalent_slugs.docx"
            create_docx(
                doc_path,
                [
                    ("Collection", "Heading1"),
                    ("Phase 1: Discovery", "Heading2"),
                    ("flowchart TD\n1 --> 2", "Normal"),
                    ("Phase 1 - Discovery", "Heading2"),
                    ("flowchart TD\n3 --> 4", "Normal"),
                ],
            )

            out_dir = Path(tmp) / "output"
            convert_one(doc_path, out_dir, make_html=True, overwrite=True)

            target_dir = out_dir / "equivalent_slugs"
            self.assertTrue((target_dir / "phase_1_discovery.mmd").is_file())
            self.assertTrue((target_dir / "phase_1_discovery_2.mmd").is_file())

    def test_no_overwrite_prevents_partial_output_on_pre_existing_files(self) -> None:
        """When --no-overwrite is active, pre-existing files cause FileExistsError before partial writes."""
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "test_doc.docx"
            create_docx(
                doc_path,
                [
                    ("Collection", "Heading1"),
                    ("Diagram Alpha", "Heading2"),
                    ("flowchart TD\nA --> B", "Normal"),
                    ("Diagram Beta", "Heading2"),
                    ("flowchart TD\nC --> D", "Normal"),
                ],
            )

            out_dir = Path(tmp) / "output"
            target_dir = out_dir / "test_doc"
            target_dir.mkdir(parents=True, exist_ok=True)

            # Pre-create the SECOND file to test pre-validation
            second_file = target_dir / "diagram_beta.mmd"
            second_file.write_text("existing content", encoding="utf-8")

            # convert_one with overwrite=False should fail immediately without creating diagram_alpha.mmd
            first_file = target_dir / "diagram_alpha.mmd"
            with self.assertRaises(FileExistsError):
                convert_one(doc_path, out_dir, make_html=False, overwrite=False)

            self.assertFalse(first_file.exists(), "Partial output occurred: diagram_alpha.mmd was created!")
            self.assertEqual(second_file.read_text(encoding="utf-8"), "existing content")


if __name__ == "__main__":
    unittest.main()

