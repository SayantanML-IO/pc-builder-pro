"""
Offline Script for NLP Vector Search (Feature #7)

This script:
1. Connects to the database.
2. Loads ALL components (CPUs, GPUs, etc.).
3. Combines their 'name' and 'description' into a single text document.
4. Uses 'sentence-transformers' to encode these documents into vectors.
5. Builds a FAISS index from these vectors.
6. Saves the FAISS index to 'component_index.faiss'.
7. Saves a JSON mapping of index position-to-component_id and component_type.
"""

import sys
import json
import faiss
import numpy as np
from pathlib import Path
from sentence_transformers import SentenceTransformer

# --- 1. Add project root to path ---
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app.database import SessionLocal, DATABASE_URL
from app.crud import COMPONENT_MODELS

print("Starting vector index build process...")

# --- 2. Load Model ---
# This model is good at understanding sentence/paragraph meaning
model_name = 'all-MiniLM-L6-v2'
print(f"Loading sentence-transformer model: '{model_name}'...")
try:
    model = SentenceTransformer(model_name)
except Exception as e:
    print(f"Error loading model: {e}")
    print("Please ensure 'sentence-transformers' is installed.")
    sys.exit(1)

db = SessionLocal()

try:
    all_documents = []
    # --- NEW: This mapping is critical ---
    # FAISS returns an integer index (0, 1, 2...);
    # we need to map that back to our real component ID (e.g., "cpu_001")
    index_to_id_map = [] 

    print("Loading all component data from database...")
    # --- 3. Load All Components ---
    for component_type, component_model in COMPONENT_MODELS.items():
        components = db.query(component_model).all()
        for comp in components:
            # Create a document for embedding
            text_doc = f"{comp.name}: {comp.description}"
            all_documents.append(text_doc)
            
            # Store the mapping
            index_to_id_map.append({
                "id": comp.id,
                "type": component_type
            })
        print(f"Loaded {len(components)} {component_type}.")

    print(f"\nTotal components to index: {len(all_documents)}")

    # --- 4. Encode Documents into Vectors ---
    print("Encoding documents into vectors... (This may take a moment)")
    embeddings = model.encode(all_documents, show_progress_bar=True)
    
    # Ensure it's a 2D float32 numpy array, as FAISS requires
    embeddings = np.array(embeddings).astype('float32')
    dimension = embeddings.shape[1]
    print(f"Encoding complete. Vector dimension: {dimension}")

    # --- 5. Build FAISS Index ---
    # We use a simple IndexFlatL2 (exact, brute-force search)
    # which is perfect for our small dataset.
    index = faiss.IndexFlatL2(dimension)
    
    # Add our vectors to the index
    index.add(embeddings)
    
    print(f"FAISS index built. Total vectors indexed: {index.ntotal}")

    # --- 6. Save Index and Mapping ---
    index_file = project_root / "component_index.faiss"
    map_file = project_root / "component_index_map.json"

    faiss.write_index(index, str(index_file))
    print(f"Index saved to: {index_file}")
    
    with open(map_file, 'w') as f:
        json.dump(index_to_id_map, f)
    print(f"ID map saved to: {map_file}")

    print("\nVector index build process complete.")

except Exception as e:
    print(f"\nAn error occurred: {e}")
finally:
    db.close()