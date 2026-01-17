"""
ML Model Loader

This module now contains loader functions that are called by the main app
during its 'lifespan' startup event.
"""

import logging
from pathlib import Path
import joblib
import json
import faiss
from sentence_transformers import SentenceTransformer
import torch
from typing import Any, Optional, Tuple, Dict, List

logger = logging.getLogger(__name__)
project_root = Path(__file__).parent.parent

# --- Set global device ---
DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
logger.info(f"ML: Using device: {DEVICE}")

# --- Loader Functions ---

def load_cpu_classifier() -> Optional[Any]:
    """Loads the CPU classifier model."""
    cpu_classifier = None
    try:
        model_path = project_root / "cpu_tier_predictor.joblib"
        cpu_classifier = joblib.load(model_path)
        logger.info(f"Successfully loaded CPU classifier model from {model_path}")
    except Exception as e:
        logger.error(f"FATAL: Could not load CPU classifier model. {e}")
    return cpu_classifier

def load_perf_model() -> Optional[Any]:
    """Loads the performance predictor model."""
    perf_model = None
    try:
        model_path = project_root / "performance_predictor.joblib"
        perf_model = joblib.load(model_path)
        logger.info(f"Successfully loaded performance model (RandomForest) from {model_path}")
    except Exception as e:
        logger.error(f"FATAL: Could not load performance model. {e}", exc_info=True)
    return perf_model

def load_nlp_search_components() -> Tuple[Optional[SentenceTransformer], Optional[faiss.Index], Optional[List[Dict]]]:
    """Loads all components for NLP search."""
    search_model = None
    search_index = None
    search_map = None
    try:
        model_name = 'all-MiniLM-L6-v2'
        index_path = project_root / "component_index.faiss"
        map_path = project_root / "component_index_map.json"
        
        logger.info(f"Loading NLP search model: '{model_name}'...")
        search_model = SentenceTransformer(model_name)
        search_model.to(DEVICE)
        
        logger.info(f"Loading FAISS index from {index_path}...")
        search_index = faiss.read_index(str(index_path))
        
        logger.info(f"Loading component index map from {map_path}...")
        with open(map_path, 'r') as f:
            search_map = json.load(f)
            
        logger.info("NLP search components loaded successfully.")
    except Exception as e:
        logger.error(f"FATAL: Could not load NLP search components. {e}")
    
    return search_model, search_index, search_map