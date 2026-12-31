from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from agent_platform.modules.agents.repository import AgentRegistryRepository
from agent_platform.modules.agents.router import router as agents_router
from agent_platform.modules.agents.router import teams_agents_router
from agent_platform.modules.agents.service import AgentRegistryService
from agent_platform.modules.teams.repository import TeamsConfigRepository
from agent_platform.modules.teams.router import router as teams_router
from agent_platform.modules.teams.service import TeamsService
from agent_platform.settings import settings


def create_app() -> FastAPI:
    app = FastAPI(
        title=settings.app_name,
        version="0.2.0",
        description="Agent Platform control-plane API",
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["http://localhost:5173"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    teams_repository = TeamsConfigRepository(settings.teams_config_path)
    app.state.teams_service = TeamsService(teams_repository)
    app.state.agent_registry_service = AgentRegistryService(
        AgentRegistryRepository(settings.agents_dir, settings.teams_config_path),
        teams_repository,
    )

    @app.get("/health", tags=["system"])
    def health():
        return {"status": "ok", "service": "agent-platform-api"}

    app.include_router(teams_router, prefix=settings.api_prefix)
    app.include_router(agents_router, prefix=settings.api_prefix)
    app.include_router(teams_agents_router, prefix=settings.api_prefix)
    return app


app = create_app()
