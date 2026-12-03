"""The README's hosting paragraph points at documentation that ships.

REQ-GFU-BUILD-010. The paragraph that ends the VPS self-hosting part of
``README.md`` used to send the reader to "the deployment guide" for the full
recipe. No such guide ships: the file that name pointed at is not part of the
repository. The sentence now points at the hosting page of the site's English
usage pages, and this test pins that two ways:

  * the paragraph no longer names a deployment guide, and
  * it carries a link whose target exists on this branch - a file that is there,
    or an anchor that is the slug of a heading of the README itself.

Placed under ``testing/suites/deploy/`` with the other tests of what the
repository ships for hosting, and deliberately NOT ``@pytest.mark.integration``,
the same ruling as ``test_workflow_pip_pins.py`` beside it: one read-only parse
of one Markdown file, no subprocess, no network. It belongs in the default gate.

The paragraph is found by its opening words, never by a line number, so an
unrelated edit above it cannot move the test onto the wrong text. A paragraph
that cannot be found fails loudly; a scan that finds nothing to check is not a
pass.

REQ-GFU-BUILD-010 is the same check over ``README.es.md``: its
paragraph used to send the reader to "la guía de despliegue", and now points at
the Spanish hosting page. The Spanish paragraph is found by its own opening
words, the stale phrase is the Spanish one, and an anchor counts as the hosting
section when its slug carries the Spanish word for it. The helpers take those
three as parameters, and their defaults are the English ones.

Controls build stand-in README text in ``tmp_path`` and read no other file of the
repository, so each one proves the helper reports the fault it is named for.
"""

from __future__ import annotations

import re
from pathlib import Path

#: Repo root: testing/suites/deploy/test_readme_deployment_pointer.py -> parents[3].
REPO_ROOT = Path(__file__).resolve().parents[3]

#: The opening words of the paragraph under test.
PARAGRAPH_OPENING = "The launcher `deploy/run_sync_backend.py` binds via"

#: The opening words of the Spanish README's paragraph.
PARAGRAPH_OPENING_ES = "El lanzador `deploy/run_sync_backend.py` se enlaza mediante"

#: What a stale pointer says: "the deployment guide", in each language. The
#: paragraph is read with its whitespace collapsed to single spaces, so a plain
#: space matches however the source wrapped the line.
STALE_GUIDE = "deployment guide"
STALE_GUIDE_ES = "gu[ií]a de despliegue"

#: Words that mark a README anchor as the hosting section's, in each language.
HOSTING_ANCHOR_WORDS = ("hosting",)
HOSTING_ANCHOR_WORDS_ES = ("alojar", "alojamiento")

#: The one site page the paragraph may point at (the alternative is an anchor of
#: the README's own hosting section).
HOSTING_PAGE_SUFFIX = "usage/hosting.md"

_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
_HEADING = re.compile(r"^(#{1,6})[ \t]+(.+?)[ \t]*#*[ \t]*$", re.MULTILINE)


def slug(heading: str) -> str:
    """The anchor GitHub gives a heading: lower case, punctuation dropped."""
    text = heading.strip().lower()
    text = re.sub(r"[^\w\- ]", "", text)
    return text.replace(" ", "-")


def heading_slugs(markdown: str) -> list[str]:
    return [slug(match.group(2)) for match in _HEADING.finditer(markdown)]


def hosting_paragraph(readme: str, opening: str = PARAGRAPH_OPENING) -> str | None:
    """The paragraph that opens with ``opening``, on one line."""
    for block in re.split(r"\n[ \t]*\n", readme):
        if block.lstrip().startswith(opening):
            return " ".join(block.split())
    return None


def pointer_problems(
    readme: str,
    root: Path,
    opening: str = PARAGRAPH_OPENING,
    stale: str = STALE_GUIDE,
    anchor_words: tuple[str, ...] = HOSTING_ANCHOR_WORDS,
) -> list[str]:
    """Every way the hosting paragraph fails to point at shipped documentation."""
    paragraph = hosting_paragraph(readme, opening)
    if paragraph is None:
        return ["the paragraph opening %r was not found" % opening]

    found: list[str] = []
    if re.search(stale, paragraph, re.IGNORECASE):
        found.append("the paragraph still names a deployment guide")

    targets = _LINK.findall(paragraph)
    if not targets:
        found.append("the paragraph carries no link")
    hosting_target_seen = False
    for target in targets:
        if "://" in target or target.startswith("mailto:"):
            continue
        path_part, _, fragment = target.partition("#")
        if path_part == "":
            if fragment not in heading_slugs(readme):
                found.append("anchor #%s is not a heading of the README" % fragment)
            elif any(word in fragment for word in anchor_words):
                hosting_target_seen = True
            continue
        file = root / path_part
        if not file.is_file():
            found.append("%s does not exist" % path_part)
            continue
        if path_part.endswith(HOSTING_PAGE_SUFFIX):
            hosting_target_seen = True
        if fragment:
            page = file.read_text(encoding="utf-8")
            if fragment not in heading_slugs(page):
                found.append("%s has no heading for #%s" % (path_part, fragment))
    if targets and not hosting_target_seen:
        found.append("no link points at the hosting page or the hosting section")
    return found


def readme_text() -> str:
    return (REPO_ROOT / "README.md").read_bytes().decode("utf-8")


def readme_text_es() -> str:
    return (REPO_ROOT / "README.es.md").read_bytes().decode("utf-8")


def pointer_problems_es(readme: str, root: Path) -> list[str]:
    """``pointer_problems`` with the Spanish opening, stale phrase and anchor words."""
    return pointer_problems(
        readme,
        root,
        opening=PARAGRAPH_OPENING_ES,
        stale=STALE_GUIDE_ES,
        anchor_words=HOSTING_ANCHOR_WORDS_ES,
    )


# --------------------------------------------------------------------------
# The requirement, against this branch's real README.
# --------------------------------------------------------------------------


def test_the_hosting_paragraph_is_found() -> None:
    assert hosting_paragraph(readme_text()) is not None


def test_the_hosting_paragraph_no_longer_names_a_deployment_guide() -> None:
    paragraph = hosting_paragraph(readme_text())

    assert paragraph is not None
    assert not re.search(r"deployment\s+guide", paragraph, re.IGNORECASE), paragraph


def test_the_hosting_paragraph_links_to_a_target_that_exists() -> None:
    paragraph = hosting_paragraph(readme_text())
    assert paragraph is not None
    targets = _LINK.findall(paragraph)

    assert targets, "the paragraph carries no link: %s" % paragraph
    for target in targets:
        path_part = target.partition("#")[0]
        if path_part:
            assert (REPO_ROOT / path_part).is_file(), "%s does not exist" % path_part


def test_the_readme_points_at_shipped_hosting_documentation() -> None:
    assert pointer_problems(readme_text(), REPO_ROOT) == []


# --------------------------------------------------------------------------
# The same requirement for the Spanish README (REQ-GFU-BUILD-010), on the real file.
# --------------------------------------------------------------------------


def test_the_spanish_hosting_paragraph_is_found() -> None:
    assert hosting_paragraph(readme_text_es(), PARAGRAPH_OPENING_ES) is not None


def test_the_spanish_hosting_paragraph_no_longer_names_a_deployment_guide() -> None:
    paragraph = hosting_paragraph(readme_text_es(), PARAGRAPH_OPENING_ES)

    assert paragraph is not None
    assert not re.search(STALE_GUIDE_ES, paragraph, re.IGNORECASE), paragraph


def test_the_spanish_hosting_paragraph_links_to_a_target_that_exists() -> None:
    paragraph = hosting_paragraph(readme_text_es(), PARAGRAPH_OPENING_ES)
    assert paragraph is not None
    targets = _LINK.findall(paragraph)

    assert targets, "the paragraph carries no link: %s" % paragraph
    for target in targets:
        path_part = target.partition("#")[0]
        if path_part:
            assert (REPO_ROOT / path_part).is_file(), "%s does not exist" % path_part


def test_the_spanish_readme_points_at_shipped_hosting_documentation() -> None:
    assert pointer_problems_es(readme_text_es(), REPO_ROOT) == []


# --------------------------------------------------------------------------
# Controls: stand-in text, so a pass above cannot be a helper that finds nothing.
# --------------------------------------------------------------------------

_STAND_IN = (
    "# Title\n\n"
    "### Hosting the real-time sync backend\n\n"
    "Intro line.\n\n"
    + PARAGRAPH_OPENING
    + " `PIXELART_SYNC_HOST` (default `0.0.0.0`)\nand `PIXELART_SYNC_PORT`. %s\n"
)


def _stand_in(tail: str) -> str:
    return _STAND_IN % tail


def test_the_old_sentence_is_reported(tmp_path: Path) -> None:
    text = _stand_in(
        "See the deployment guide for the full recipe,\n"
        "the connection-ceiling notes, and the localhost-provable acceptance run."
    )

    found = pointer_problems(text, tmp_path)

    assert "the paragraph still names a deployment guide" in found, found
    assert "the paragraph carries no link" in found, found


def test_a_link_to_a_missing_page_is_reported(tmp_path: Path) -> None:
    text = _stand_in("See the [hosting page](docs/site/pages/en/usage/hosting.md).")

    found = pointer_problems(text, tmp_path)

    assert "docs/site/pages/en/usage/hosting.md does not exist" in found, found


def test_an_anchor_without_a_heading_is_reported(tmp_path: Path) -> None:
    text = _stand_in("See [the section](#hosting-options-that-do-not-exist).")

    found = pointer_problems(text, tmp_path)

    assert any("is not a heading of the README" in item for item in found), found


def test_a_link_to_a_file_that_is_not_hosting_documentation_is_reported(
    tmp_path: Path,
) -> None:
    (tmp_path / "CONTRIBUTING.md").write_text("# Contributing\n", encoding="utf-8")
    text = _stand_in("See [the rules](CONTRIBUTING.md).")

    found = pointer_problems(text, tmp_path)

    assert "no link points at the hosting page or the hosting section" in found, found


def test_a_page_and_an_anchor_that_exist_are_accepted(tmp_path: Path) -> None:
    page = tmp_path / "docs" / "site" / "pages" / "en" / "usage" / "hosting.md"
    page.parent.mkdir(parents=True)
    page.write_text("# Hosting\n", encoding="utf-8")

    by_page = _stand_in("See the [hosting page](docs/site/pages/en/usage/hosting.md).")
    by_anchor = _stand_in("See [the section](#hosting-the-real-time-sync-backend).")

    assert pointer_problems(by_page, tmp_path) == []
    assert pointer_problems(by_anchor, tmp_path) == []


def test_a_readme_without_the_paragraph_is_reported(tmp_path: Path) -> None:
    found = pointer_problems("# Title\n\nNothing about hosting here.\n", tmp_path)

    assert len(found) == 1 and "was not found" in found[0], found


_STAND_IN_ES = (
    "# Título\n\n"
    "### Alojar el backend de sincronización en tiempo real\n\n"
    "Línea de introducción.\n\n"
    + PARAGRAPH_OPENING_ES
    + " `PIXELART_SYNC_HOST` (por defecto `0.0.0.0`)\ny `PIXELART_SYNC_PORT`. %s\n"
)


def _stand_in_es(tail: str) -> str:
    return _STAND_IN_ES % tail


def test_the_old_spanish_sentence_is_reported(tmp_path: Path) -> None:
    text = _stand_in_es(
        "Consulta la guía de despliegue para la receta completa, las notas\n"
        "sobre el límite de conexiones, y la ejecución de aceptación."
    )

    found = pointer_problems_es(text, tmp_path)

    assert "the paragraph still names a deployment guide" in found, found
    assert "the paragraph carries no link" in found, found


def test_a_spanish_link_to_a_missing_page_is_reported(tmp_path: Path) -> None:
    text = _stand_in_es("Véase la [página](docs/site/pages/es/usage/hosting.md).")

    found = pointer_problems_es(text, tmp_path)

    assert "docs/site/pages/es/usage/hosting.md does not exist" in found, found


def test_a_spanish_anchor_without_a_heading_is_reported(tmp_path: Path) -> None:
    text = _stand_in_es("Véase [la sección](#alojamiento-que-no-existe).")

    found = pointer_problems_es(text, tmp_path)

    assert any("is not a heading of the README" in item for item in found), found


def test_a_spanish_link_to_a_file_that_is_not_hosting_documentation_is_reported(
    tmp_path: Path,
) -> None:
    (tmp_path / "CONTRIBUTING.md").write_text("# Contribuir\n", encoding="utf-8")
    text = _stand_in_es("Véase [las reglas](CONTRIBUTING.md).")

    found = pointer_problems_es(text, tmp_path)

    assert "no link points at the hosting page or the hosting section" in found, found


def test_a_spanish_page_and_an_anchor_that_exist_are_accepted(tmp_path: Path) -> None:
    page = tmp_path / "docs" / "site" / "pages" / "es" / "usage" / "hosting.md"
    page.parent.mkdir(parents=True)
    page.write_text("# Alojamiento\n", encoding="utf-8")

    by_page = _stand_in_es("Véase la [página](docs/site/pages/es/usage/hosting.md).")
    by_anchor = _stand_in_es(
        "Véase [la sección](#alojar-el-backend-de-sincronización-en-tiempo-real)."
    )

    assert pointer_problems_es(by_page, tmp_path) == []
    assert pointer_problems_es(by_anchor, tmp_path) == []


def test_a_spanish_readme_without_the_paragraph_is_reported(tmp_path: Path) -> None:
    found = pointer_problems_es("# Título\n\nNada sobre alojamiento.\n", tmp_path)

    assert len(found) == 1 and "was not found" in found[0], found
