#!/usr/bin/env python3
"""
Word → Mermaid.js converter

Purpose:
    Convert a structured Word document into Mermaid diagram files and optional
    runnable Mermaid HTML pages.

Expected Word structure:
    Heading 1 = document / diagram collection title
    Heading 2 = individual diagram title
    Body text under each Heading 2 = Mermaid code

Example Word body under Heading 2:
    flowchart TD
    A[Start] --> B{Decision?}
    B -->|Yes| C[Continue]
    B -->|No| D[Revise]

Single file:
    python src/course_generator/tools/word_to_mermaid.py \
      --input imports/mermaid/literature_review_mermaid_branching_demo.docx \
      --output-dir output/mermaid \
      --html

Glob mode:
    python src/course_generator/tools/word_to_mermaid.py \
      --input-glob "imports/mermaid/**/*.docx" \
      --output-dir output/mermaid \
      --html
"""

from __future__ import annotations

import argparse
import glob
import html
import re
import sys
from pathlib import Path

try:
    import mammoth
except ImportError:
    print(
        "Missing dependency: mammoth\n\n"
        "Install it with:\n"
        "  pip install mammoth\n",
        file=sys.stderr,
    )
    raise


HEADING_RE = re.compile(r"<h([1-6])(?:\s+[^>]*)?>(.*?)</h\1>", re.IGNORECASE | re.DOTALL)
BLOCK_RE = re.compile(r"(<h[1-6](?:\s+[^>]*)?>.*?</h[1-6]>)", re.IGNORECASE | re.DOTALL)

MERMAID_DIAGRAM_TYPES: tuple[str, ...] = (
    "flowchart",
    "flowchart-elk",
    "graph",
    "sequencediagram",
    "classdiagram",
    "statediagram",
    "statediagram-v2",
    "erdiagram",
    "journey",
    "gantt",
    "pie",
    "mindmap",
    "timeline",
    "quadrantchart",
    "requirementdiagram",
    "gitgraph",
    "sankey-beta",
    "block-beta",
    "packet-beta",
    "architecture-beta",
    "xychart-beta",
    "kanban",
    "c4context",
    "c4container",
    "c4component",
    "c4dynamic",
    "c4deployment",
)


def clean_text(value: str) -> str:
    value = html.unescape(value)
    value = value.replace("\xa0", " ")
    value = value.replace("\r\n", "\n").replace("\r", "\n")
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


def strip_html(value: str) -> str:
    value = re.sub(r"<br\s*/?>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"</p\s*>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"<p\s*>", "", value, flags=re.IGNORECASE)
    value = re.sub(r"</li\s*>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r"<li\s*>", "", value, flags=re.IGNORECASE)
    value = re.sub(r"</?(ul|ol)\s*>", "\n", value, flags=re.IGNORECASE)
    value = re.sub(r'<a\s+[^>]*href="([^"]+)"[^>]*>(.*?)</a>', lambda m: m.group(1), value, flags=re.IGNORECASE | re.DOTALL)
    value = re.sub(r"<[^>]+>", "", value)
    return clean_text(value)


def slugify(value: str) -> str:
    value = value.lower().strip()
    value = re.sub(r"[^a-z0-9]+", "_", value)
    value = value.strip("_")
    return value or "diagram"


def convert_docx_to_html(docx_path: Path) -> str:
    try:
        with docx_path.open("rb") as docx_file:
            result = mammoth.convert_to_html(docx_file)
    except Exception as exc:
        raise ValueError(f"Failed to read Word document {docx_path}: {exc}") from exc

    if result.messages:
        print(f"\nMammoth messages for {docx_path}:")
        for message in result.messages:
            print(f"  - {message}")

    return result.value


def split_html_by_headings(html_text: str) -> list[tuple[int, str, str]]:
    parts = BLOCK_RE.split(html_text)
    sections: list[tuple[int, str, str]] = []

    current_level: int | None = None
    current_title: str | None = None
    current_body: list[str] = []

    for part in parts:
        if not part.strip():
            continue

        heading_match = HEADING_RE.match(part.strip())
        if heading_match:
            if current_level is not None and current_title is not None:
                sections.append((current_level, current_title, "\n".join(current_body)))

            current_level = int(heading_match.group(1))
            current_title = strip_html(heading_match.group(2))
            current_body = []
        else:
            if current_level is not None:
                current_body.append(part)

    if current_level is not None and current_title is not None:
        sections.append((current_level, current_title, "\n".join(current_body)))

    return sections


def extract_mermaid_diagrams(docx_path: Path) -> tuple[str, list[tuple[str, str]]]:
    html_text = convert_docx_to_html(docx_path)
    sections = split_html_by_headings(html_text)

    if not sections:
        raise ValueError(
            f"No headings found in {docx_path}. Use Heading 1 for the title and Heading 2 for diagrams."
        )

    collection_title = docx_path.stem.replace("_", " ").replace("-", " ").title()
    diagrams: list[tuple[str, str]] = []

    current_title: str | None = None
    current_body: list[str] = []

    for level, title, body_html in sections:
        body_text = strip_html(body_html)

        if level == 1:
            collection_title = title or collection_title
            continue

        if level == 2:
            if current_title and current_body:
                diagrams.append((current_title, clean_text("\n".join(current_body))))

            current_title = title
            current_body = []
            if body_text:
                current_body.append(body_text)
            continue

        if current_title:
            if body_text:
                current_body.append(body_text)

    if current_title and current_body:
        diagrams.append((current_title, clean_text("\n".join(current_body))))

    if not diagrams:
        raise ValueError(
            f"No Heading 2 diagram sections found in {docx_path}. Use Heading 2 for each Mermaid diagram."
        )

    return collection_title, diagrams


def ensure_mermaid_header(code: str) -> str:
    stripped = code.strip()
    if not stripped:
        return "flowchart TD\n"

    lines = stripped.splitlines()
    idx = 0
    n = len(lines)

    # Check for YAML frontmatter block (starts with ---)
    if lines[0].strip().startswith("---"):
        idx = 1
        while idx < n and not lines[idx].strip().startswith("---"):
            idx += 1
        if idx < n:
            idx += 1  # past the closing --- line

    # Skip comments, directives, and empty lines
    insert_idx = idx
    while idx < n:
        line_s = lines[idx].strip()
        if not line_s or line_s.startswith("%%"):
            idx += 1
            insert_idx = idx
        else:
            break

    if idx < n:
        first_semantic = lines[idx].strip().lower()
        for dt in MERMAID_DIAGRAM_TYPES:
            if first_semantic.startswith(dt):
                return stripped

    # No known diagram type found: insert flowchart TD before first semantic line
    lines.insert(insert_idx, "flowchart TD")
    return "\n".join(lines)


def get_mermaid_js(vendor_path: Path | None = None) -> str | None:
    if vendor_path is not None:
        vpath = Path(vendor_path)
        if vpath.is_file():
            return vpath.read_text(encoding="utf-8")
        return None

    vendor_js = Path(__file__).resolve().parent / "vendor" / "mermaid.min.js"
    if vendor_js.is_file():
        return vendor_js.read_text(encoding="utf-8")
    return None


def html_page(
    title: str,
    diagrams: list[tuple[str, str]],
    offline: bool = False,
    vendor_path: Path | None = None,
) -> str:
    diagram_blocks = []
    for diagram_title, code in diagrams:
        diagram_blocks.append(
            f"<section>\n"
            f"  <h2>{html.escape(diagram_title)}</h2>\n"
            f"  <pre class=\"mermaid\">\n{html.escape(ensure_mermaid_header(code))}\n  </pre>\n"
            f"</section>"
        )

    if offline:
        mermaid_js = get_mermaid_js(vendor_path)
        if mermaid_js:
            script_block = (
                f"<script>{mermaid_js}</script>\n"
                f"<script>\n"
                f"  mermaid.initialize({{ startOnLoad: true }});\n"
                f"</script>"
            )
        else:
            script_block = """<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
  mermaid.initialize({ startOnLoad: true });
</script>"""
    else:
        script_block = """<script type="module">
  import mermaid from 'https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs';
  mermaid.initialize({ startOnLoad: true });
</script>"""

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>{html.escape(title)}</title>
  <style>
    body {{
      font-family: Arial, sans-serif;
      margin: 2rem;
      line-height: 1.5;
      background: #ffffff;
      color: #222222;
    }}
    main {{
      max-width: 1100px;
      margin: 0 auto;
    }}
    section {{
      margin: 2rem 0;
      padding: 1rem;
      border: 1px solid #dddddd;
      border-radius: 8px;
    }}
    .mermaid {{
      text-align: center;
    }}
  </style>
</head>
<body>
<main>
  <h1>{html.escape(title)}</h1>
  {''.join(diagram_blocks)}
</main>
{script_block}
</body>
</html>
"""


def convert_one(
    input_path: Path,
    output_dir: Path,
    make_html: bool = False,
    overwrite: bool = True,
    offline: bool = False,
    vendor_path: Path | None = None,
) -> None:
    title, diagrams = extract_mermaid_diagrams(input_path)

    target_dir = output_dir / input_path.stem
    target_dir.mkdir(parents=True, exist_ok=True)

    # Pre-compute unique filenames for all diagrams to prevent collisions
    used_slugs: dict[str, int] = {}
    diagram_outputs: list[tuple[str, Path, str]] = []

    for diagram_title, code in diagrams:
        base_slug = slugify(diagram_title)
        count = used_slugs.get(base_slug, 0) + 1
        used_slugs[base_slug] = count
        if count == 1:
            filename = f"{base_slug}.mmd"
        else:
            filename = f"{base_slug}_{count}.mmd"
        diagram_outputs.append((diagram_title, target_dir / filename, code))

    html_path = target_dir / "index.html" if make_html else None

    # Pre-validation for --no-overwrite to prevent partial output
    if not overwrite:
        for _, out_path, _ in diagram_outputs:
            if out_path.exists():
                raise FileExistsError(f"Output already exists: {out_path}")
        if html_path and html_path.exists():
            raise FileExistsError(f"Output already exists: {html_path}")

    # Write .mmd files
    for _, out_path, code in diagram_outputs:
        out_path.write_text(ensure_mermaid_header(code) + "\n", encoding="utf-8")
        print(f"Created: {out_path}")

    # Write HTML if requested
    if html_path:
        html_path.write_text(
            html_page(title, diagrams, offline=offline, vendor_path=vendor_path),
            encoding="utf-8",
        )
        print(f"Created: {html_path}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Convert Word .docx files into Mermaid .mmd and HTML files.")

    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--input", type=Path, help="Path to a single .docx file.")
    mode.add_argument("--input-glob", help='Glob pattern, e.g. "imports/mermaid/**/*.docx".')

    parser.add_argument("--output-dir", type=Path, default=Path("output/mermaid"), help="Output directory. Default: output/mermaid")
    parser.add_argument("--html", action="store_true", help="Also create a runnable Mermaid.js index.html page.")
    parser.add_argument("--offline", action="store_true", help="Generate self-contained offline HTML embedding local Mermaid.js vendor asset.")
    parser.add_argument("--vendor", type=Path, default=None, help="Path to local mermaid.min.js asset (used with --offline).")
    parser.add_argument("--no-overwrite", action="store_true", help="Do not overwrite existing files.")

    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    try:
        args = parse_args(argv)
        overwrite = not args.no_overwrite

        if args.input:
            if not args.input.exists():
                print(f"Error: Input file not found: {args.input}", file=sys.stderr)
                return 1
            if args.input.suffix.lower() != ".docx":
                print(f"Error: Input must be a .docx file: {args.input}", file=sys.stderr)
                return 1
            convert_one(
                args.input,
                args.output_dir,
                make_html=args.html,
                overwrite=overwrite,
                offline=args.offline,
                vendor_path=args.vendor,
            )
            return 0

        matched_strings = sorted(glob.glob(args.input_glob, recursive=True))
        input_paths = [Path(p) for p in matched_strings]
        if not input_paths:
            print(f"Error: No files matched: {args.input_glob}", file=sys.stderr)
            return 1

        docx_paths = [p for p in input_paths if p.suffix.lower() == ".docx"]
        if not docx_paths:
            print(f"Error: No .docx files matched pattern: {args.input_glob}", file=sys.stderr)
            return 1

        for input_path in docx_paths:
            convert_one(
                input_path,
                args.output_dir,
                make_html=args.html,
                overwrite=overwrite,
                offline=args.offline,
                vendor_path=args.vendor,
            )
        return 0

    except (ValueError, FileExistsError, FileNotFoundError) as err:
        print(f"Error: {err}", file=sys.stderr)
        return 1
    except Exception as err:
        print(f"Unexpected error: {err}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
