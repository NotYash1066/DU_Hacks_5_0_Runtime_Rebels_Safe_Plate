from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from app.models.schemas import AnalysisRequest, AnalysisResponse
from app.services.analysis_orchestrator import AnalysisOrchestrator

app = FastAPI(title="Safe-Plate API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

orchestrator = AnalysisOrchestrator()

@app.post("/analyze", response_model=AnalysisResponse)
async def analyze_ingredients(request: AnalysisRequest):
    try:
        return orchestrator.analyze(request)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/history")
async def get_history():
    return orchestrator.get_history()

@app.get("/")
async def root():
    return {"message": "Safe-Plate API is running"}
