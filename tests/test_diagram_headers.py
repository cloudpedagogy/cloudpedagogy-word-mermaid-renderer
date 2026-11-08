from __future__ import annotations

import unittest

from word_to_mermaid import ensure_mermaid_header


class TestDiagramHeaders(unittest.TestCase):
    def test_standard_flowchart_header_preserved(self) -> None:
        code = "flowchart TD\nA --> B"
        self.assertEqual(ensure_mermaid_header(code), code)

        code_lr = "flowchart LR\nStart --> End"
        self.assertEqual(ensure_mermaid_header(code_lr), code_lr)

    def test_bare_flowchart_prepends_flowchart_td(self) -> None:
        code = "A[Start] --> B{Decision?}\nB -->|Yes| C[Done]"
        expected = "flowchart TD\nA[Start] --> B{Decision?}\nB -->|Yes| C[Done]"
        self.assertEqual(ensure_mermaid_header(code), expected)

    def test_yaml_frontmatter_with_declaration_preserved(self) -> None:
        code = """---
title: System Overview
config:
  theme: neutral
---
flowchart LR
A --> B"""
        self.assertEqual(ensure_mermaid_header(code), code)

    def test_yaml_frontmatter_with_bare_syntax_inserts_header_after_frontmatter(self) -> None:
        code = """---
title: System Overview
---
A[Start] --> B[End]"""
        expected = """---
title: System Overview
---
flowchart TD
A[Start] --> B[End]"""
        self.assertEqual(ensure_mermaid_header(code), expected)

    def test_mermaid_directive_with_declaration_preserved(self) -> None:
        code = """%%{init: {'theme': 'dark'}}%%
sequenceDiagram
Alice->>Bob: Hello"""
        self.assertEqual(ensure_mermaid_header(code), code)

    def test_mermaid_directive_with_bare_syntax_inserts_header_after_directive(self) -> None:
        code = """%%{init: {'theme': 'dark'}}%%
A --> B"""
        expected = """%%{init: {'theme': 'dark'}}%%
flowchart TD
A --> B"""
        self.assertEqual(ensure_mermaid_header(code), expected)

    def test_leading_comments_with_declaration_preserved(self) -> None:
        code = """%% Architectural decision
%% Author: Alice
classDiagram
class Animal"""
        self.assertEqual(ensure_mermaid_header(code), code)

    def test_leading_comments_with_bare_syntax_inserts_header_after_comments(self) -> None:
        code = """%% This is a note
%% Another note
A --> B"""
        expected = """%% This is a note
%% Another note
flowchart TD
A --> B"""
        self.assertEqual(ensure_mermaid_header(code), expected)

    def test_frontmatter_plus_directive_plus_comment_with_bare_syntax(self) -> None:
        code = """---
title: Multi Block
---
%%{init: {'theme': 'forest'}}%%
%% Leading note
A --> B"""
        expected = """---
title: Multi Block
---
%%{init: {'theme': 'forest'}}%%
%% Leading note
flowchart TD
A --> B"""
        self.assertEqual(ensure_mermaid_header(code), expected)

    def test_modern_v10_diagram_types_recognized(self) -> None:
        modern_types = [
            "sankey-beta\nBio-conversion,Losses,26.862",
            "block-beta\ncolumns 1\nblock:root",
            "packet-beta\n0-15: \"Source Port\"",
            "architecture-beta\ngroup api(logos:aws-lambda)[API]",
            "xychart-beta\ntitle \"Sales\"\nx-axis [jan, feb]\ny-axis \"Revenue\" 0 --> 100",
            "kanban\ntodo\n  task1",
            "C4Context\ntitle System Context",
            "C4Container\ntitle Container Diagram",
            "C4Component\ntitle Component Diagram",
            "gitGraph\ncommit",
            "stateDiagram-v2\n[*] --> State1",
            "mindmap\nroot((Root))",
            "quadrantChart\ntitle Reach and engagement",
        ]
        for snippet in modern_types:
            with self.subTest(snippet=snippet.splitlines()[0]):
                self.assertEqual(ensure_mermaid_header(snippet), snippet)

    def test_empty_and_whitespace_code(self) -> None:
        self.assertEqual(ensure_mermaid_header(""), "flowchart TD\n")
        self.assertEqual(ensure_mermaid_header("   \n\n  "), "flowchart TD\n")


if __name__ == "__main__":
    unittest.main()

