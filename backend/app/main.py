"""FastAPI entry point: builds the app and registers every bounded context."""

from fastapi import FastAPI

from app.identity import module as identity_module
from app.indexing import module as indexing_module
from app.knowledge import module as knowledge_module
from app.shared.events import bus
from app.shared.http import install_error_handlers
from app.shared.module import Module
from app.sources import module as sources_module


def build_modules() -> list[Module]:
    return [
        identity_module.build(),
        sources_module.build(),
        indexing_module.build(),
        knowledge_module.build(),
    ]


def create_app() -> FastAPI:
    app = FastAPI(title="RepoGuide")
    install_error_handlers(app)

    @app.get("/health", tags=["meta"])
    async def health() -> dict[str, str]:
        return {"status": "ok"}

    for module in build_modules():
        if module.router is not None:
            app.include_router(module.router)
        for event_type, handler in module.subscribers:
            bus.subscribe(event_type, handler)

    return app


app = create_app()
