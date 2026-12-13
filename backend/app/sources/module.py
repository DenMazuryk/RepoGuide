"""Wires the sources context. Adapters and services get added here as features land."""

from fastapi import APIRouter

from app.shared.module import Module


def build() -> Module:
    return Module(name="sources", router=APIRouter(prefix="/sources", tags=["sources"]))
