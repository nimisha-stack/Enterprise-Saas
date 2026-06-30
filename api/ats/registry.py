"""
ats/registry.py — Factory that builds the right connector from an
`ats_integrations` row. Adding a new ATS = write one connector class + register
it here. Business logic never imports a concrete connector directly.
"""
from __future__ import annotations
from typing import Callable

from .base import ATSConnector
from .freshteam import FreshteamConnector
from .mock import MockConnector

_REGISTRY: dict[str, Callable[..., ATSConnector]] = {
    FreshteamConnector.provider: FreshteamConnector,
    MockConnector.provider: MockConnector,
    # "greenhouse": GreenhouseConnector,   <- add later, no business-logic change
    # "lever":      LeverConnector,
    # "workable":   WorkableConnector,
}


def get_connector(provider: str, credentials: dict) -> ATSConnector:
    try:
        factory = _REGISTRY[provider]
    except KeyError:
        raise ValueError(f"no ATS connector registered for provider '{provider}'. "
                         f"available: {', '.join(_REGISTRY)}")
    return factory(credentials)


def register(provider: str, factory: Callable[..., ATSConnector]) -> None:
    _REGISTRY[provider] = factory
