from __future__ import annotations

import io
import zipfile
from pathlib import Path


def create_docx(path: Path, paragraphs: list[tuple[str, str | None]]) -> None:
    """Create a minimal valid .docx file containing the given paragraphs and styles."""
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(
            "[Content_Types].xml",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml"/>
  <Default Extension="xml" ContentType="application/xml"/>
  <Override PartName="/word/document.xml" ContentType="application/vnd.openxmlformats-officedocument.wordprocessingml.document.main+xml"/>
</Types>""",
        )
        z.writestr(
            "_rels/.rels",
            """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Id="rId1" Type="http://schemas.openxmlformats.org/officeDocument/2006/relationships/officeDocument" Target="word/document.xml"/>
</Relationships>""",
        )
        p_xml = []
        for text, style in paragraphs:
            # Escape XML special characters
            escaped_text = (
                text.replace("&", "&amp;")
                .replace("<", "&lt;")
                .replace(">", "&gt;")
            )
            if style:
                p_xml.append(
                    f'<w:p><w:pPr><w:pStyle w:val="{style}"/></w:pPr><w:r><w:t xml:space="preserve">{escaped_text}</w:t></w:r></w:p>'
                )
            else:
                p_xml.append(
                    f'<w:p><w:r><w:t xml:space="preserve">{escaped_text}</w:t></w:r></w:p>'
                )

        doc_xml = f"""<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<w:document xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main">
  <w:body>{''.join(p_xml)}</w:body>
</w:document>"""
        z.writestr("word/document.xml", doc_xml)

    path.write_bytes(buf.getvalue())

