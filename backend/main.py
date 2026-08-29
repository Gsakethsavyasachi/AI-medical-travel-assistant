from fastapi import FastAPI

from backend.api.hospitals import router as hospital_router
from backend.api.maps import router as maps_router
from backend.api.recommendations import router as recommendations_router
from backend.api.assistant import router as assistant_router



app = FastAPI(
    title="AI Medical Travel Assistant",
    description="AI-powered medical travel assistance platform",
    version="1.0.0"
)


app.include_router(hospital_router)
app.include_router(maps_router)
app.include_router(recommendations_router)
app.include_router(assistant_router)


@app.get("/")
def root():

    return {
        "message": "AI Medical Travel Assistant API is running",
        "status": "success"
    }


@app.get("/health")
def health():

    return {
        "status": "healthy"
    }