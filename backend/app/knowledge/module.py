"""Wires the knowledge context. Adapters and services get added here as features land."""

from fastapi import APIRouter

from app.shared.module import Module


def build() -> Module:
    return Module(name="knowledge", router=APIRouter(prefix="/knowledge", tags=["knowledge"]))
