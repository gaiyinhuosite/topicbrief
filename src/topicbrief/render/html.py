"""Self-contained HTML and email HTML renderers."""

from functools import lru_cache
from importlib.resources import files

from jinja2 import DictLoader, Environment, StrictUndefined, select_autoescape

from topicbrief.models import Briefing
from topicbrief.render.view import briefing_view

_TEMPLATE_NAMES = ("brief.html.j2", "email.html.j2")


def render_html(briefing: Briefing) -> str:
    return _render("brief.html.j2", briefing)


def render_email(briefing: Briefing) -> str:
    return _render("email.html.j2", briefing)


def _render(template_name: str, briefing: Briefing) -> str:
    text = _environment().get_template(template_name).render(**briefing_view(briefing))
    if text.endswith("\n"):
        return text
    return text + "\n"


@lru_cache(maxsize=1)
def _environment() -> Environment:
    loader = DictLoader({name: _template_text(name) for name in _TEMPLATE_NAMES})
    return Environment(
        loader=loader,
        autoescape=select_autoescape(["html", "j2"]),
        undefined=StrictUndefined,
        trim_blocks=True,
        lstrip_blocks=True,
    )


def _template_text(name: str) -> str:
    resource = files("topicbrief.render").joinpath("templates", name)
    return resource.read_text(encoding="utf-8")
