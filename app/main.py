"""
PC Builder Pro - FastAPI API
"""

import sys
from pathlib import Path
from fastapi import FastAPI, Depends, HTTPException, Request
from sqlalchemy.orm import Session
from typing import List, Optional, Dict, Any
import logging 
import pandas as pd
import numpy as np
from pydantic import BaseModel
from contextlib import asynccontextmanager # <-- NEW IMPORT

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

# Import all our new modules
from app import crud, models, schemas, optimizer
from app.database import SessionLocal, engine, get_db
from app.checker import CompatibilityChecker
from app.groq_client import GroqExplainer, MockGroqExplainer
from app.crud import COMPONENT_MODELS

# --- MODIFIED: Import model *loaders* not models ---
from app.ml_models import (
    load_cpu_classifier,
    load_perf_model,
    load_nlp_search_components
)
# --- END MODIFIED ---

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# --- MODIFIED: Remove dangerous DB creation line ---
# models.Base.metadata.create_all(bind=engine) # <-- REMOVED
# We will manage the database with Alembic in the next step
# --- END MODIFIED ---


# --- MODIFIED: Add Lifespan for Model Loading ---
@asynccontextmanager
async def lifespan(app: FastAPI):
    """
    Load ML models and other resources on startup.
    This runs ONCE and stores models in app.state.
    """
    logger.info("Application startup...")
    
    # Load models
    app.state.cpu_classifier = load_cpu_classifier()
    app.state.perf_model = load_perf_model()
    search_model, search_index, search_map = load_nlp_search_components()
    app.state.search_model = search_model
    app.state.search_index = search_index
    app.state.search_map = search_map

    # Load checker
    app.state.checker = CompatibilityChecker()
    
    # Load LLM client
    try:
        app.state.explainer = GroqExplainer()
        app.state.llm_status = "active"
    except Exception as e:
        app.state.explainer = MockGroqExplainer()
        app.state.llm_status = f"mock (Error: {e})"
    
    logger.info("ML models and clients loaded.")
    
    yield
    
    # Code below yield runs on shutdown (e.g., app.state.db.close())
    logger.info("Application shutdown...")
# --- END MODIFIED ---


# --- App Initialization ---
app = FastAPI(
    title="PC Builder Pro API",
    description="API for PC hardware compatibility checking.",
    version="1.0.0",
    lifespan=lifespan  # <-- MODIFIED: Add lifespan
)

# --- MODIFIED: Global Dependencies & ML Model Loading ---
# We now use dependencies to get these from app.state

def get_checker(request: Request) -> CompatibilityChecker:
    return request.app.state.checker

def get_explainer(request: Request) -> GroqExplainer:
    return request.app.state.explainer

def get_llm_status(request: Request) -> str:
    return request.app.state.llm_status

def get_cpu_classifier(request: Request) -> Any:
    if not request.app.state.cpu_classifier:
        raise HTTPException(status_code=503, detail="CPU classifier model is not loaded. Service unavailable.")
    return request.app.state.cpu_classifier

def get_perf_model(request: Request) -> Any:
    if not request.app.state.perf_model:
        raise HTTPException(status_code=503, detail="Performance predictor model is not loaded. Service unavailable.")
    return request.app.state.perf_model

class NLPSearchModels(BaseModel):
    model: Any
    index: Any
    map: Any

def get_nlp_search(request: Request) -> NLPSearchModels:
    if not (request.app.state.search_model and request.app.state.search_index and request.app.state.search_map):
        raise HTTPException(status_code=503, detail="NLP search service is not loaded. Service unavailable.")
    return NLPSearchModels(
        model=request.app.state.search_model,
        index=request.app.state.search_index,
        map=request.app.state.search_map
    )
# --- END MODIFIED ---


# --- API Endpoints ---
@app.get("/", summary="API Root", tags=["General"])
def read_root():
    return {"message": "Welcome to the PC Builder Pro API"}

@app.get("/health", summary="Health Check", tags=["General"])
def health_check(
    db: Session = Depends(get_db),
    llm_status: str = Depends(get_llm_status),
    cpu_model: Optional[Any] = Depends(get_cpu_classifier),
    perf_model: Optional[Any] = Depends(get_perf_model),
    nlp_models: Optional[NLPSearchModels] = Depends(get_nlp_search)
):
    try:
        crud.get_components(db=db, component_type="cpus", filters={}, limit=1)
        db_status = "ok"
    except Exception as e:
        db_status = f"error ({e})"
    
    ml_models = {
        "cpu_tier_classifier": "loaded" if cpu_model else "failed",
        "performance_predictor": "loaded" if perf_model else "failed",
        "nlp_search": "loaded" if nlp_models else "failed"
    }
    return {
        "status": "ok", "database_status": db_status,
        "llm_status": llm_status, "ml_models": ml_models
    }

@app.get("/components/{component_type}", tags=["Components"])
def read_components_list(
    component_type: str, request: Request, db: Session = Depends(get_db)
):
    if component_type not in COMPONENT_MODELS:
        raise HTTPException(status_code=404, detail=f"Component type '{component_type}' not found.")
    filters = dict(request.query_params)
    return crud.get_components(db=db, component_type=component_type, filters=filters)

@app.post("/check/build", response_model=schemas.CompatibilityReport, tags=["Checker"])
async def check_full_build(
    build: schemas.PCBuild, 
    use_llm: bool = True,
    checker: CompatibilityChecker = Depends(get_checker),
    explainer: GroqExplainer = Depends(get_explainer),
    llm_status: str = Depends(get_llm_status)
):
    try:
        report = checker.check_build(build)
        if use_llm and llm_status != "mock":
            report = await explainer.enhance_full_report(report)
        return report
    except Exception as e:
        logger.error(f"Error checking build: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error checking build: {e}")

# --- Feature #1 Endpoint ---
class CPUPredictRequest(BaseModel):
    cores: int; threads: int; base_clock: float; boost_clock: Optional[float] = None

@app.post("/predict/cpu_tier", tags=["Predict"])
def predict_cpu_tier(
    cpu_specs: CPUPredictRequest,
    cpu_classifier: Any = Depends(get_cpu_classifier) # <-- MODIFIED
):
    try:
        boost_clock = cpu_specs.boost_clock or cpu_specs.base_clock
        input_data = pd.DataFrame(
            [{"cores": cpu_specs.cores, "threads": cpu_specs.threads, "base_clock": cpu_specs.base_clock, "boost_clock": boost_clock}],
            columns=["cores", "threads", "base_clock", "boost_clock"]
        )
        prediction = cpu_classifier.predict(input_data)
        predicted_tier = prediction[0]
        return {"predicted_tier": predicted_tier}
    except Exception as e:
        logger.error(f"Error during CPU tier prediction: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction error: {e}")

# --- Feature #2 Endpoint ---
class PerformancePredictRequest(BaseModel):
    cpu_cores: int; cpu_threads: int; cpu_boost_clock: float;
    gpu_vram: int; gpu_boost_clock: int;
    ram_capacity: int; ram_speed: int

@app.post("/predict/performance", tags=["Predict"])
def predict_performance(
    build_specs: PerformancePredictRequest,
    perf_model: Any = Depends(get_perf_model) # <-- MODIFIED
):
    try:
        # 1. Create a 2D array/DataFrame
        input_data = pd.DataFrame(
            [{
                "cpu_cores": build_specs.cpu_cores,
                "cpu_threads": build_specs.cpu_threads,
                "cpu_boost_clock": build_specs.cpu_boost_clock,
                "gpu_vram": build_specs.gpu_vram,
                "gpu_boost_clock": build_specs.gpu_boost_clock,
                "ram_capacity": build_specs.ram_capacity,
                "ram_speed": build_specs.ram_speed
            }],
            columns=[
                "cpu_cores", "cpu_threads", "cpu_boost_clock",
                "gpu_vram", "gpu_boost_clock", "ram_capacity", "ram_speed"
            ]
        )
        
        # 2. No scaler needed for RandomForest!
        prediction = perf_model.predict(input_data)
        
        # 3. Get the single value
        predicted_score = float(prediction[0])
        
        return {"predicted_timespy_score": round( predicted_score)}
    except Exception as e:
        logger.error(f"Error during performance prediction: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Prediction error: {e}")

# --- Feature #6 Endpoint ---
@app.get("/recommend/upgrade/{component_type}/{component_id}", tags=["Recommend"])
def recommend_upgrades(
    component_type: str, component_id: str, db: Session = Depends(get_db)
):
    if component_type not in COMPONENT_MODELS:
        raise HTTPException(status_code=404, detail=f"Component type '{component_type}' not found.")
    base_component = crud.get_component_by_id(db, component_type, component_id)
    if not base_component:
        raise HTTPException(status_code=404, detail=f"Component with ID '{component_id}' not found.")
    try:
        recommendations = crud.get_upgrade_recommendations(
            db=db, component_type=component_type, base_component=base_component
        )
        return recommendations
    except Exception as e:
        logger.error(f"Error getting recommendations: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Error: {e}")

# --- Feature #7 Endpoint ---
@app.get("/search/nlp", tags=["Search"])
def nlp_search(
    q: str, 
    k: int = 5, 
    db: Session = Depends(get_db),
    nlp_models: NLPSearchModels = Depends(get_nlp_search) # <-- MODIFIED
):
    try:
        query_vector = nlp_models.model.encode([q]).astype('float32')
        distances, indices = nlp_models.index.search(query_vector, k)
        results = []
        for i, dist in zip(indices[0], distances[0]):
            if i == -1: continue
            id_map = nlp_models.map[i]
            component_type, component_id = id_map["type"], id_map["id"]
            component_data = crud.get_component_by_id(db, component_type, component_id)
            if component_data:
                results.append({
                    "component_type": component_type, "component": component_data,
                    "similarity_score": float(dist) 
                })
        return results
    except Exception as e:
        logger.error(f"Error during NLP search: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Search error: {e}")

# --- Feature #8 Endpoint ---
@app.get("/optimize/build", tags=["Optimize"])
def optimize_build(
    budget: float, 
    db: Session = Depends(get_db),
    perf_model: Any = Depends(get_perf_model) # <-- MODIFIED
):
    try:
        # --- MODIFIED: Pass the model to the optimizer ---
        result = optimizer.run_optimizer(db, budget, perf_model)
        # --- END MODIFIED ---
        
        if not result:
            raise HTTPException(
                status_code=404, 
                detail=f"Could not find a valid build for ${budget}. Try a higher budget."
            )
        return result
    except Exception as e:
        logger.error(f"Error during optimization: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=f"Optimization error: {e}")


# --- Main (for Uvicorn) ---
if __name__ == "__main__":
    import uvicorn
    print("Starting PC Builder Pro API...")
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)