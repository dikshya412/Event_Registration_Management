from django import template
from django.utils.safestring import mark_safe

from ..sanitizers import plain_text_excerpt, sanitize_rich_text


register = template.Library()


@register.filter(name='rich_text')
def rich_text(value):
    """Render sanitized event rich text."""
    return mark_safe(sanitize_rich_text(value))


@register.filter(name='plain_text_excerpt')
def plain_text(value, length=160):
    """Return a plain-text excerpt of rich event text."""
    try:
        length = int(length)
    except (TypeError, ValueError):
        length = 160
    return plain_text_excerpt(value, length)
