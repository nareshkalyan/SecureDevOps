from app.api.users import router as users_router
from app.api.auth import router as auth_router
from app.api.workspaces import router as workspaces_router
from app.api.documents import router as documents_router
from app.api.workspace_members import router as workspace_members_router

from fastapi import FastAPI

app = FastAPI(
    title="SecureDevOps API",
    description="Secure Team Workspace and Document Management Portal",
    version="1.0.0"
)
app.include_router(auth_router)
app.include_router(users_router)
app.include_router(workspaces_router)
app.include_router(documents_router)
app.include_router(workspace_members_router)

@app.get("/")
def home():
    return {
        "message": "Welcome to SecureDevOps API",
        "status": "running"
    }