from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from tests.helpers import create_docx
from word_to_mermaid import (
    clean_text,
    extract_mermaid_diagrams,
    slugify,
    split_html_by_headings,
    strip_html,
)


class TestParser(unittest.TestCase):
    def test_clean_text_entity_decoding(self) -> None:
        """clean_text should properly unescape standard and numeric HTML entities."""
        # Non-breaking space
        self.assertEqual(clean_text("A&nbsp;-->&nbsp;B"), "A --> B")
        # Quotes and apostrophes
        self.assertEqual(clean_text("&quot;quoted&quot; &#39;apostrophe&#39; &#x27;hex&#x27;"), '"quoted" \'apostrophe\' \'hex\'')
        # Smart quotes / numeric entities
        self.assertEqual(clean_text("&#8220;Hello&#8221;"), "“Hello”")
        # Comparison and ampersand
        self.assertEqual(clean_text("A &lt; B &amp;&amp; C &gt; D"), "A < B && C > D")
        # Normalize newlines
        self.assertEqual(clean_text("line1\r\nline2\rline3\n\n\n\nline4"), "line1\nline2\nline3\n\nline4")

    def test_strip_html_tags(self) -> None:
        """strip_html should convert paragraphs and breaks to newlines and strip remaining tags."""
        raw = "<p>flowchart TD</p><p>A --&gt; B<br/>B --&gt; C</p>"
        expected = "flowchart TD\nA --> B\nB --> C"
        self.assertEqual(strip_html(raw), expected)

        # Code and span tags stripped cleanly
        code_wrapped = "<p><code>graph LR</code></p><p><span>X --&gt; Y</span></p>"
        self.assertEqual(strip_html(code_wrapped), "graph LR\nX --> Y")

    def test_slugify(self) -> None:
        self.assertEqual(slugify("Simple Diagram"), "simple_diagram")
        self.assertEqual(slugify("  Workflow 1: Review & Revise!  "), "workflow_1_review_revise")
        self.assertEqual(slugify("---Special---"), "special")
        self.assertEqual(slugify("???"), "diagram")
        self.assertEqual(slugify(""), "diagram")

    def test_split_html_by_headings_with_attributes(self) -> None:
        """Headings with attributes (id, class) must be parsed correctly."""
        html_input = (
            '<h1 id="title" class="doc-header">Main Title</h1>'
            "<p>Intro text</p>"
            '<h2 class="section">Diagram One</h2>'
            "<p>flowchart TD<br/>A --> B</p>"
        )
        sections = split_html_by_headings(html_input)
        self.assertEqual(len(sections), 2)
        self.assertEqual(sections[0][0], 1)
        self.assertEqual(sections[0][1], "Main Title")
        self.assertEqual(sections[1][0], 2)
        self.assertEqual(sections[1][1], "Diagram One")

    def test_extract_mermaid_diagrams_multiple_headings(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "sample.docx"
            create_docx(
                doc_path,
                [
                    ("My Diagram Collection", "Heading1"),
                    ("First Flow", "Heading2"),
                    ("flowchart TD\nA --> B", "Normal"),
                    ("Sub-point under first flow", "Heading3"),
                    ("B --> C", "Normal"),
                    ("Second Flow", "Heading2"),
                    ("sequenceDiagram\nAlice->>Bob: Hi", "Normal"),
                ],
            )

            title, diagrams = extract_mermaid_diagrams(doc_path)
            self.assertEqual(title, "My Diagram Collection")
            self.assertEqual(len(diagrams), 2)
            self.assertEqual(diagrams[0][0], "First Flow")
            self.assertIn("A --> B", diagrams[0][1])
            self.assertIn("B --> C", diagrams[0][1])  # heading 3 content included
            self.assertEqual(diagrams[1][0], "Second Flow")
            self.assertIn("Alice->>Bob: Hi", diagrams[1][1])

    def test_fallback_collection_title_when_heading1_absent(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            doc_path = Path(tmp) / "my_custom_project.docx"
            create_docx(
                doc_path,
                [
                    ("Overview", "Heading2"),
                    ("flowchart TD\nStart --> Finish", "Normal"),
                ],
            )

            title, diagrams = extract_mermaid_diagrams(doc_path)
            self.assertEqual(title, "My Custom Project")
            self.assertEqual(len(diagrams), 1)


if __name__ == "__main__":
    unittest.main()

