"""Ontaix is in English: every export it writes and every message it answers.

The exports are read back from the real export endpoint over a model built through the
proposals; the messages are real refusals of the API, asked for in other languages.
"""

from __future__ import annotations

import io
import re
import zipfile

import httpx
import pytest
from docx import Document
from rdflib import Graph, Literal

from tests.conftest import TenantFixture
from tests.test_export import MEDIA_TYPES, RDF_FORMATS, build_model, export

pytestmark = pytest.mark.asyncio(loop_scope="session")

OTHER_LANGUAGES = ("fr-FR,fr;q=0.9", "de-DE", "es", "*")
# The texts the Word document writes of its own, in the order it writes its headings.
WORD_TITLE = "Ontaix export"
WORD_SECTIONS = ("Domains", "Entity hierarchy", "Relationships", "Equivalences")
WORD_LABELS = ("Scope: ", "Date: ", "Tenant: ")


# proves: US-001/C5
# proves: NFR-UXA-03 [part]
async def test_every_export_is_in_english(client: httpx.AsyncClient, tenant: TenantFixture) -> None:
    await build_model(client, tenant)

    for fmt in MEDIA_TYPES:
        response = await export(client, tenant.builder, fmt, scope="all")
        assert response.status_code == 200, (fmt, response.text)
        if fmt in RDF_FORMATS:
            graph = Graph().parse(data=response.content, format=RDF_FORMATS[fmt])
            languages = {
                o.language for o in graph.objects() if isinstance(o, Literal) and o.language
            }
            assert languages == {"en"}, fmt
        elif fmt == "owx":
            languages = set(re.findall(rb'xml:lang="([^"]*)"', response.content))
            assert languages == {b"en"}
        else:
            document = Document(io.BytesIO(response.content))
            texts = [(p.style.name, p.text) for p in document.paragraphs]
            assert ("Title", WORD_TITLE) in texts
            for name in WORD_SECTIONS:
                assert ("Heading 2", name) in texts
            for label in WORD_LABELS:
                assert any(text.startswith(label) for _, text in texts), label
            with zipfile.ZipFile(io.BytesIO(response.content)) as archive:
                xml = "".join(
                    archive.read(n).decode("utf-8")
                    for n in archive.namelist()
                    if n.startswith("word/") and n.endswith(".xml")
                )
            # The language of the text (w:val) is English wherever the document declares one.
            languages = set(re.findall(r'<w:lang\b[^>]*\bw:val="([^"]+)"', xml))
            assert languages and all(lang.startswith("en-") for lang in languages), languages


# proves: US-001/C5
# proves: NFR-UXA-03 [part]
async def test_a_message_is_the_same_english_text_whatever_language_is_asked(
    client: httpx.AsyncClient, tenant: TenantFixture
) -> None:
    refusals = [
        ("GET", "/export", {"params": {"scope": "all", "format": "pdf"}}),
        ("GET", "/export", {"params": {"scope": "company", "format": "owl"}}),
        ("POST", "/proposals/batch", {"json": {"drafts": [{"type": "nothing"}]}}),
        ("POST", "/proposals/00000000-0000-0000-0000-000000000000/approve", {}),
    ]
    for method, path, kwargs in refusals:
        english = await client.request(method, path, headers=tenant.builder.headers, **kwargs)
        assert english.status_code >= 400, (path, english.text)
        body = english.json()
        texts = [body.get("title"), body.get("detail")] + [
            e.get("message") for e in body.get("errors", []) if isinstance(e, dict)
        ]
        assert any(texts), body
        for text in filter(None, texts):
            # English text: ASCII letters, digits and punctuation only.
            assert text.isascii(), text
        for language in OTHER_LANGUAGES:
            asked = await client.request(
                method,
                path,
                headers={**tenant.builder.headers, "Accept-Language": language},
                **kwargs,
            )
            assert asked.status_code == english.status_code
            assert asked.json() == body
            assert asked.headers.get("content-language", "en").startswith("en")
