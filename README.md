# CloudPedagogy Word-to-Mermaid Renderer

Convert structured Microsoft Word documents into Mermaid diagram source files and optional interactive HTML pages.

The renderer lets authors define diagram collections in Word using familiar heading styles. Mermaid syntax written beneath each diagram heading is extracted into reusable `.mmd` files. With the `--html` option, the script also creates a browser-based page that renders all diagrams using Mermaid.js.

## Live demo

[Open the Literature Review Branching Flow demonstration](http://cloudpedagogy-word-mermaid-renderer.s3-website.eu-west-2.amazonaws.com/)

## Features

- converts `.docx` documents into Mermaid `.mmd` files;
- uses Word Heading 1 for the diagram collection title;
- uses Word Heading 2 to define individual diagrams;
- supports multiple diagrams in one Word document;
- supports single-file and batch conversion;
- generates an optional standalone `index.html` page;
- supports self-contained offline HTML generation via `--offline`;
- automatically adds `flowchart TD` when a Mermaid diagram type is omitted;
- recognises YAML frontmatter, Mermaid directives, comments, and modern diagram types;
- creates safe filenames with deterministic collision resolution from diagram titles;
- creates output directories automatically;
- supports protection against overwriting existing output.

## Project files

```text
.
├── README.md
├── requirements.txt
├── word_to_mermaid.py
├── literature_review_mermaid_branching_demo.docx
├── vendor/
│   └── mermaid.min.js
├── tests/
└── output/
    └── mermaid/
```

## Requirements

- Python 3.10 or later
- [Mammoth](https://github.com/mwilliamson/python-mammoth)
- an internet connection when viewing the default HTML page (loads Mermaid.js from CDN), or use `--offline` to generate completely self-contained offline pages

The converter does not require Quarto, Node.js or a local Mermaid installation.

## Installation

Open Terminal in the repository root.

### macOS or Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
```

### Windows PowerShell

```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements.txt
```

## Word document structure

The converter interprets the Word document as follows:

| Word content | Purpose |
|---|---|
| Heading 1 | Title of the diagram collection |
| Heading 2 | Title of an individual Mermaid diagram |
| Normal text below Heading 2 | Mermaid diagram code |

Use Word's built-in heading styles. Making text larger or bold does not create a semantic heading.

### Example

```text
Literature Review Diagrams                  [Heading 1]

Branching Workflow                          [Heading 2]

flowchart TD                                [Normal]
A[Start] --> B{Define question?}            [Normal]
B -->|Yes| C[Search databases]              [Normal]
B -->|No| D[Revise topic]                   [Normal]

Simple Linear Version                       [Heading 2]

flowchart LR                                [Normal]
A[Start] --> B[Search] --> C[Review]         [Normal]
```

Each Heading 2 section becomes a separate `.mmd` file.

## Supported Mermaid diagrams

The script recognises common Mermaid diagram declarations, including:

- `flowchart`
- `graph`
- `sequenceDiagram`
- `classDiagram`
- `stateDiagram`
- `stateDiagram-v2`
- `erDiagram`
- `journey`
- `gantt`
- `pie`
- `mindmap`
- `timeline`
- `quadrantChart`
- `requirementDiagram`
- `gitGraph`
- `sankey-beta`
- `block-beta`
- `packet-beta`
- `architecture-beta`
- `xychart-beta`
- `kanban`
- `C4Context` / `C4Container` / `C4Component` / `C4Dynamic` / `C4Deployment`

The converter also inspects past YAML frontmatter (`---`), initialization directives (`%%{...}%%`), and leading comments (`%%`) to detect diagram declarations. If no recognised diagram declaration is found, the script automatically adds:

```text
flowchart TD
```

## Run the supplied demonstration

With `word_to_mermaid.py` and `literature_review_mermaid_branching_demo.docx` in the repository root, run:

```bash
python3 word_to_mermaid.py \
  --input literature_review_mermaid_branching_demo.docx \
  --output-dir output/mermaid \
  --html
```

The tested example creates:

```text
output/mermaid/literature_review_mermaid_branching_demo/
├── branching_literature_review_workflow.mmd
├── simple_linear_version.mmd
└── index.html
```

## View the generated HTML

You can open `index.html` directly in a browser. For more consistent browser behaviour, serve the output with Python:

```bash
python3 -m http.server 8000 \
  --directory output/mermaid/literature_review_mermaid_branching_demo
```

Then open:

```text
http://localhost:8000/
```

Stop the local server with `Control+C`.

## Generate only Mermaid source files

Omit `--html` when you need only the reusable `.mmd` files:

```bash
python3 word_to_mermaid.py \
  --input literature_review_mermaid_branching_demo.docx \
  --output-dir output/mermaid
```

## Convert another Word document

```bash
python3 word_to_mermaid.py \
  --input path/to/diagrams.docx \
  --output-dir output/mermaid \
  --html
```

The converter creates a separate output folder based on the Word document's filename.

## Convert multiple Word documents

Use `--input-glob` to process multiple documents:

```bash
python3 word_to_mermaid.py \
  --input-glob "imports/mermaid/**/*.docx" \
  --output-dir output/mermaid \
  --html
```

Keep the glob pattern in quotation marks so the converter receives it unchanged.

## Prevent overwriting

By default, existing diagram files are replaced. Use `--no-overwrite` to stop when an output file already exists:

```bash
python3 word_to_mermaid.py \
  --input literature_review_mermaid_branching_demo.docx \
  --output-dir output/mermaid \
  --html \
  --no-overwrite
```

## Command-line options

| Option | Description |
|---|---|
| `--input PATH` | Convert one `.docx` file |
| `--input-glob PATTERN` | Convert multiple matching `.docx` files |
| `--output-dir PATH` | Output directory; default: `output/mermaid` |
| `--html` | Also generate a runnable Mermaid.js `index.html` page |
| `--offline` | Generate self-contained offline HTML embedding local Mermaid.js |
| `--vendor PATH` | Path to custom `mermaid.min.js` asset (used with `--offline`) |
| `--no-overwrite` | Refuse to overwrite existing output files |
| `-h`, `--help` | Display command help |

`--input` and `--input-glob` are mutually exclusive, and one of them is required.

## Offline mode

Use `--offline` alongside `--html` to generate an `index.html` file that embeds the local bundled Mermaid.js library directly:

```bash
python3 word_to_mermaid.py \
  --input literature_review_mermaid_branching_demo.docx \
  --output-dir output/mermaid \
  --html \
  --offline
```

The resulting HTML page can be viewed on an air-gapped or offline computer without any internet connection.

## Running tests

Run the automated test suite using Python's built-in `unittest` framework:

```bash
python3 -m unittest discover -s tests -v
```

## How the HTML output works

The generated HTML contains the diagram source and loads Mermaid.js version 10 from:

```text
https://cdn.jsdelivr.net/npm/mermaid@10/dist/mermaid.esm.min.mjs
```

This keeps the generated project small and avoids requiring Node.js. The diagrams require an internet connection unless the HTML template is modified to use a locally downloaded copy of Mermaid.js.

## Troubleshooting

### `python3: command not found`

Install Python 3 and reopen Terminal.

### `Missing dependency: mammoth`

Activate the virtual environment and install the requirements:

```bash
source .venv/bin/activate
python3 -m pip install -r requirements.txt
```

### `No headings found`

Apply Word's built-in **Heading 1** style to the collection title and **Heading 2** to each diagram title.

### `No Heading 2 diagram sections found`

Ensure that every Mermaid diagram has a Heading 2 title followed by its Mermaid code as normal body text.

### Mermaid displays a syntax error

Open the relevant `.mmd` file and check its Mermaid syntax. Pay particular attention to:

- missing node brackets;
- incomplete arrows;
- unmatched quotation marks;
- unsupported diagram keywords;
- duplicated or invalid node identifiers.

### The HTML page is blank

Check your internet connection because the page loads Mermaid.js from a CDN. You can also use the local Python web-server command shown above and inspect the browser console for syntax or loading errors.

### `Output already exists`

Remove `--no-overwrite` to replace existing files, or select a different output directory.

## Accessibility and quality assurance

Before publishing a diagram:

- ensure that labels are concise and meaningful;
- use sufficient colour contrast if applying custom Mermaid styling;
- avoid diagrams that become excessively wide or dense;
- test the diagram at different screen sizes;
- provide a text description or equivalent structured explanation for complex diagrams;
- verify that the reading order and relationships remain understandable without relying only on colour.

## Licence

This project can be distributed under the MIT Licence.
