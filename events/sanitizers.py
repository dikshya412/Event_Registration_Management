import html
import re

import nh3


ALLOWED_TAGS = {
    'p',
    'br',
    'strong',
    'em',
    'u',
    's',
    'h2',
    'h3',
    'h4',
    'ul',
    'ol',
    'li',
    'blockquote',
    'a',
    'hr',
}

ALLOWED_ATTRIBUTES = {
    'a': {'href', 'target'},
}


def sanitize_rich_text(value: str | None) -> str:
    """Sanitize event rich text using a strict allowlist."""
    if not value:
        return ''
    return nh3.clean(
        value,
        tags=ALLOWED_TAGS,
        attributes=ALLOWED_ATTRIBUTES,
        link_rel='noopener noreferrer',
        url_schemes={'http', 'https', 'mailto', 'tel'},
    )


def plain_text_excerpt(value: str | None, length: int = 160) -> str:
    """Strip HTML and truncate rich text for compact event cards."""
    if not value:
        return ''
    text = nh3.clean(
        value,
        tags=set(),
        clean_content_tags={'script', 'style', 'template'},
        attributes={},
    )
    text = html.unescape(text)
    text = re.sub(r'\s+', ' ', text).strip()
    if len(text) <= length:
        return text
    return f'{text[:length].rstrip()}...'
