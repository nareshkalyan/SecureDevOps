from fastapi import FastAPI

app = FastAPI(
    title="SecureDevOps API",
    description="Secure Team Workspace and Document Management Portal",
    version="1.0.0"
)

@app.get("/")
def home():
    return {
        "message": "Welcome to SecureDevOps API",
        "status": "running"
    }