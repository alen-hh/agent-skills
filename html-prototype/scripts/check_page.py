#!/usr/bin/env python3
"""Static checks for an html-prototype page. Does not open a browser."""

import re
import sys
from pathlib import Path

# Image slots may use https://placehold.co/{width}x{height} and nothing else remote.
# 600x400 is only the service's homepage example, so the tag's width and height
# must match the URL. No color, format, query, or @2x suffix.
PLACEHOLD = re.compile(r"^https://placehold\.co/(\d+)(?:x(\d+))?$", re.IGNORECASE)
IMG_TAG = re.compile(r"<img\b[^>]*>", re.IGNORECASE)
ATTR = re.compile(
    r"""([:\w-]+)\s*=\s*(['"])(.*?)\2""",
    re.IGNORECASE | re.DOTALL,
)
REMOTE_URL = re.compile(r"""https?://[^\s'"<>)]+""", re.IGNORECASE)
PLACEHOLD_MIN = 10
PLACEHOLD_MAX = 4000
MEDIA = re.compile(r"@media\b", re.IGNORECASE)
CONTAINER = re.compile(r"@container\b", re.IGNORECASE)
HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
CSS_COMMENT = re.compile(r"/\*.*?\*/", re.DOTALL)

REQUIRED = (
    "animation: none",
    "transition: none",
    "1440px",
    "grid-template-rows: 1fr auto 1fr",
)


def parse_placehold(url: str) -> tuple[int, int] | str:
    match = PLACEHOLD.fullmatch(url.strip())
    if not match:
        return (
            "image slots use https://placehold.co/{width}x{height} "
            "with no color, format, query, or @2x"
        )
    width = int(match.group(1))
    height = int(match.group(2) or match.group(1))
    if not (
        PLACEHOLD_MIN <= width <= PLACEHOLD_MAX
        and PLACEHOLD_MIN <= height <= PLACEHOLD_MAX
    ):
        return (
            f"placehold.co size {width}x{height} is outside "
            f"{PLACEHOLD_MIN}–{PLACEHOLD_MAX}"
        )
    return width, height


def tag_attrs(tag: str) -> dict[str, str]:
    return {match.group(1).lower(): match.group(3) for match in ATTR.finditer(tag)}


def check_images(text: str) -> list[str]:
    errors: list[str] = []
    for tag in IMG_TAG.findall(text):
        attrs = tag_attrs(tag)
        src = attrs.get("src", "").strip()
        parsed = parse_placehold(src)
        if isinstance(parsed, str):
            errors.append(f"<img>: {parsed}")
            continue
        width, height = parsed
        try:
            attr_w = int(attrs["width"])
            attr_h = int(attrs["height"])
        except (KeyError, ValueError):
            errors.append(
                f"<img src={src!r}> needs integer width and height "
                f"matching {width} and {height}"
            )
            continue
        if (attr_w, attr_h) != (width, height):
            errors.append(
                f"<img> is {attr_w}x{attr_h} but the placehold.co URL is "
                f"{width}x{height}; size the URL to the slot"
            )
        alt = attrs.get("alt", "").strip()
        if not alt:
            errors.append(f"<img src={src!r}> needs an alt describing the image")
    return errors


def strip_img_srcs(text: str) -> str:
    def blank_src(tag: str) -> str:
        def repl(match: re.Match[str]) -> str:
            if match.group(1).lower() != "src":
                return match.group(0)
            quote = match.group(2)
            return f"src={quote}{quote}"

        return ATTR.sub(repl, tag)

    return IMG_TAG.sub(lambda match: blank_src(match.group(0)), text)


def check_remote(text: str) -> list[str]:
    """Flag remote assets after placehold.co img src values are removed."""
    errors: list[str] = []
    remaining = strip_img_srcs(text)
    seen: set[str] = set()
    for url in REMOTE_URL.findall(remaining):
        if url in seen:
            continue
        seen.add(url)
        errors.append(
            f"remote URL {url}; image slots use "
            "https://placehold.co/{width}x{height} on an <img>"
        )
    return errors


def check(path: Path) -> list[str]:
    errors: list[str] = []
    if not path.is_file():
        return [f"not a file: {path}"]
    if path.suffix.lower() not in {".html", ".htm"}:
        errors.append("expected an .html file")
    text = path.read_text(encoding="utf-8")
    # Comments may name @media while forbidding it. Judge the page, not the note.
    text = HTML_COMMENT.sub("", text)
    text = CSS_COMMENT.sub("", text)
    if MEDIA.search(text):
        errors.append("found @media; this prototype is desktop-only")
    if CONTAINER.search(text):
        errors.append("found @container; this prototype is desktop-only")
    errors.extend(check_images(text))
    errors.extend(check_remote(text))
    for snippet in REQUIRED:
        if snippet not in text:
            errors.append(f"missing template rule: {snippet}")
    return errors


def main(argv: list[str]) -> int:
    if len(argv) < 2:
        print(
            "usage: python3 check_page.py <screen.html> [more.html]",
            file=sys.stderr,
        )
        return 2
    failed = False
    for raw in argv[1:]:
        path = Path(raw)
        errors = check(path)
        if errors:
            failed = True
            print(f"fail {path}")
            for err in errors:
                print(f"  - {err}")
        else:
            print(f"ok {path}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
