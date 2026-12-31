from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent_platform.modules.teams.repository import TeamsConfigRepository
from agent_platform.modules.teams.router import router as teams_router
from agent_platform.modules.teams.service import TeamsService
from agent_platform.settings import settings


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, version="0.1.0", description="Agent Platform API")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.state.teams_service = TeamsService(TeamsConfigRepository(settings.teams_config_path))

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok", "service": "agent-platform-api"}

    app.include_router(teams_router, prefix=settings.api_prefix)
    return app


app = create_app()
