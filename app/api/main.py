
from fastapi import FastAPI, Depends

from app.api.routes.recruitment import (
    router as recruitment_router,
)

from app.api.routes.workflows import (
    router as workflow_router,
)

from app.api.routes.identity import (
    router as identity_router,
)

from app.api.dependencies import (
    require_client_access,
)


from app.api.routes.monitoring import router as monitoring_router


app = FastAPI(
    title="Recruitment Bottleneck Intelligence API",
    description=(
        "AI-powered recruitment monitoring, "
        "bottleneck investigation and resolution platform."
    ),
    version="1.0.0",
)


# --------------------------------------------------
# Protected recruitment intelligence endpoints
# --------------------------------------------------

app.include_router(
    recruitment_router,
    dependencies=[
        Depends(require_client_access),
    ],
)


# --------------------------------------------------
# Protected workflow intelligence endpoints
# --------------------------------------------------

app.include_router(
    workflow_router,
)


# --------------------------------------------------
# Protected identity endpoints
# --------------------------------------------------

app.include_router(
    identity_router,
)


# --------------------------------------------------
# Public application information
# --------------------------------------------------

@app.get("/")
def root():

    return {
        "application": (
            "Recruitment Bottleneck Intelligence"
        ),
        "version": "1.0.0",
        "status": "running",
    }


# --------------------------------------------------
# Public health check
# --------------------------------------------------

@app.get("/health")
def health_check():

    return {
        "status": "healthy",
        "service": (
            "recruitment-intelligence-api"
        ),
    }

app.include_router(monitoring_router)
