from __future__ import annotations


class CareerArchitectError(Exception):
    """Base exception for all Career Architect errors."""
    pass


class ConfigurationError(CareerArchitectError):
    """Raised when configuration is invalid or missing."""
    pass


class ParseError(CareerArchitectError):
    """Raised when parsing job descriptions or source materials fails."""
    pass


class ScrapeError(CareerArchitectError):
    """Raised when fetching or scraping job postings fails."""
    pass


class APIError(CareerArchitectError):
    """Raised when external API calls (e.g., local Ollama) fail."""
    pass
