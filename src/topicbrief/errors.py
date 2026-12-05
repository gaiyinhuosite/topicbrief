"""Expected failures raised by the briefing pipeline."""


class TopicBriefError(Exception):
    """Base class for errors the CLI reports without a traceback."""


class ConfigError(TopicBriefError):
    """The topic config is missing or invalid."""


class SourceError(TopicBriefError):
    """A source adapter could not produce documents."""


class SummarizerError(TopicBriefError):
    """The optional summarizer plugin could not finish."""


class RenderError(TopicBriefError):
    """A briefing field could not be rendered safely."""


class HttpError(TopicBriefError):
    """A live HTTP call failed. Tests and the sample config do not make one."""

    def __init__(self, message: str, *, status: int | None = None, body: str = "") -> None:
        super().__init__(message)
        self.status = status
        self.body = body
