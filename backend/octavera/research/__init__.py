"""Research sources (plan sec. 6): modular connectors, each enable/disable-able.
Every finding carries its URL and retrieval timestamp. Nothing is invented:
a connector that fails returns an error record, never a made-up number."""
from .base import (Connector, ConnectorError, Finding, ResearchCache, ResearchRunner,
                   UNAVAILABLE_SOURCES, clean_query, http_fetcher)
from .connectors import ALL_CONNECTORS, default_connectors

__all__ = ["Connector", "ConnectorError", "Finding", "ResearchCache", "ResearchRunner",
           "UNAVAILABLE_SOURCES", "clean_query", "http_fetcher", "ALL_CONNECTORS", "default_connectors"]
