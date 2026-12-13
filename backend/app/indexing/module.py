"""Wires the indexing context. No HTTP router: job status reaches the UI through sources."""

from app.shared.module import Module


def build() -> Module:
    return Module(name="indexing")
