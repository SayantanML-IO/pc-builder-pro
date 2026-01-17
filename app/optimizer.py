"""
Feature #8: Build Optimizer (Genetic Algorithm)

This module uses the 'deap' library to find the "best" PC build
for a given budget.
"""

import sys
import random
import json
from pathlib import Path
from typing import Optional, Any
from deap import base, creator, tools, algorithms
from sqlalchemy.orm import Session
import pandas as pd

# --- MODIFIED: REMOVED perf_model import ---
# We now pass perf_model in as an argument to run_optimizer
# --- END MODIFIED ---

# Add project root to path
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from app import crud, models, schemas
from app.checker import CompatibilityChecker

# --- MODIFIED: Import Tiers and Scores from the correct files ---
from app.constants import PerformanceTier
from app.checker import TIER_SCORES # <-- This was moved from the line above
# --- END MODIFIED ---


# --- 1. Global Setup ---

checker = CompatibilityChecker()

# Define the "fitness"
creator.create("FitnessMax", base.Fitness, weights=(1.0,))
# Define an "individual"
creator.create("Individual", list, fitness=creator.FitnessMax)

toolbox = base.Toolbox()

# --- 2. Helper Function: Get All Components ---

def get_component_pools(db: Session) -> dict:
    """
    Fetches all components from the DB and organizes them by type.
    """
    pools = {}
    for comp_type in crud.COMPONENT_MODELS.keys():
        pools[comp_type] = crud.get_components(db, comp_type, {}, limit=1000)
    
    required_types = ['cpus', 'motherboards', 'rams', 'cpu_coolers', 'cases', 'psus']
    for req_type in required_types:
        if not pools.get(req_type):
            raise ValueError(f"Database has no components of type '{req_type}'. Cannot optimize.")
            
    return pools

# --- 3. Fitness Function (The Core Logic) ---

def evaluate(
    individual: list, 
    budget: float, 
    component_pools: dict, 
    perf_model: Any  # <-- MODIFIED: Pass in the model
) -> tuple[int]:
    """
    Fitness function.
    'individual' is a list of 8 integers (indices for each pool).
    """
    try:
        # --- 3a. Assemble the Build ---
        cpu = component_pools['cpus'][individual[0]]
        mobo = component_pools['motherboards'][individual[1]]
        ram = component_pools['rams'][individual[2]]
        cooler = component_pools['cpu_coolers'][individual[3]]
        case = component_pools['cases'][individual[4]]
        psu = component_pools['psus'][individual[5]]
        
        gpu_idx = individual[6]
        gpu = component_pools['gpus'][gpu_idx] if gpu_idx != -1 else None
        
        storage_idx = individual[7]
        storage = [component_pools['storage'][storage_idx]] if storage_idx != -1 else []

        # --- 3b. Check Price ---
        total_price = sum(
            c.price for c in [cpu, mobo, ram, cooler, case, psu, gpu] if c
        )
        if storage:
            total_price += storage[0].price
            
        if total_price > budget:
            return (0,) # Exceeds budget, 0 fitness

        # --- 3c. Check Compatibility ---
        build_schema = schemas.PCBuild(
            cpu=schemas.CPU.model_validate(cpu),
            motherboard=schemas.Motherboard.model_validate(mobo),
            ram=schemas.RAM.model_validate(ram),
            cpu_cooler=schemas.CPUCooler.model_validate(cooler),
            case=schemas.Case.model_validate(case),
            psu=schemas.PSU.model_validate(psu),
            gpu=schemas.GPU.model_validate(gpu) if gpu else None,
            storage=[schemas.Storage.model_validate(s) for s in storage]
        )
        
        report = checker.check_build(build_schema)
        
        if report.overall_status == "fail":
            return (0,) # Incompatible build, 0 fitness

        # --- 3d. Get Performance Score ---
        if not gpu:
            score = 1000 # Low-end integrated graphics score
        else:
            try:
                # 1. Create a 2D array/DataFrame
                input_data = pd.DataFrame(
                    [{
                        "cpu_cores": cpu.cores,
                        "cpu_threads": cpu.threads,
                        "cpu_boost_clock": cpu.boost_clock or cpu.base_clock,
                        "gpu_vram": gpu.vram,
                        "gpu_boost_clock": gpu.boost_clock or gpu.base_clock,
                        "ram_capacity": ram.capacity,
                        "ram_speed": ram.speed
                    }],
                    columns=[
                        "cpu_cores", "cpu_threads", "cpu_boost_clock",
                        "gpu_vram", "gpu_boost_clock", "ram_capacity", "ram_speed"
                    ]
                )
                
                # 2. No scaler needed for RandomForest!
                prediction = perf_model.predict(input_data)
                
                # 3. Get the single value
                score = float(prediction[0])
                
            except Exception:
                return (0,) # Error during prediction

        # --- 3e. NEW: Common Sense Penalties ---
        
        # 1. Punish compatibility warnings
        if report.overall_status == "warnings":
            score *= 0.5 # 50% score penalty

        # 2. Punish illogical CPU/Mobo combinations
        # (e.g., Entry-level i3 on a High-end Z790 board)
        if (cpu.tier == PerformanceTier.ENTRY and "Z" in mobo.chipset):
            score *= 0.1 # 90% score penalty

        # 3. Punish high-end CPUs on cheap boards
        if (cpu.tier in [PerformanceTier.HIGH_END, PerformanceTier.ULTRA] and "B" in mobo.chipset):
             score *= 0.5 # 50% score penalty

        # 4. Punish severe CPU/GPU bottlenecks
        if gpu:
            try:
                cpu_score = TIER_SCORES[cpu.tier]
                gpu_score = TIER_SCORES[gpu.tier]
                # Punish if tiers are 2 or more levels apart
                if abs(cpu_score - gpu_score) >= 2:
                    score *= 0.2 # 80% score penalty
            except KeyError:
                pass # Tiers might be "Unknown"

        # --- END NEW ---

        return (score + 1,) # Return the final, penalized score

    except Exception:
        return (0,)

# --- 4. Genetic Algorithm Runner ---

# --- MODIFIED: Accept perf_model as an argument ---
def run_optimizer(db: Session, budget: float, perf_model: Any) -> Optional[dict]:
# --- END MODIFIED ---
    """
    Sets up and runs the genetic algorithm.
    """
    
    # --- 4a. Load component pools ---
    try:
        component_pools = get_component_pools(db)
    except ValueError as e:
        print(f"Error: {e}")
        return None # Cannot run

    # --- 4b. Register GA functions ---
    toolbox.register("attr_cpu", random.randint, 0, len(component_pools['cpus']) - 1)
    toolbox.register("attr_mobo", random.randint, 0, len(component_pools['motherboards']) - 1)
    toolbox.register("attr_ram", random.randint, 0, len(component_pools['rams']) - 1)
    toolbox.register("attr_cooler", random.randint, 0, len(component_pools['cpu_coolers']) - 1)
    toolbox.register("attr_case", random.randint, 0, len(component_pools['cases']) - 1)
    toolbox.register("attr_psu", random.randint, 0, len(component_pools['psus']) - 1)
    toolbox.register("attr_gpu", random.randint, -1, len(component_pools['gpus']) - 1)
    toolbox.register("attr_storage", random.randint, -1, len(component_pools['storage']) - 1)

    toolbox.register(
        "individual",
        tools.initCycle,
        creator.Individual,
        (
            toolbox.attr_cpu, toolbox.attr_mobo, toolbox.attr_ram,
            toolbox.attr_cooler, toolbox.attr_case, toolbox.attr_psu,
            toolbox.attr_gpu, toolbox.attr_storage
        ),
        n=1
    )
    
    toolbox.register("population", tools.initRepeat, list, toolbox.individual)
    
    # --- MODIFIED: Pass perf_model to the evaluate function ---
    toolbox.register("evaluate", evaluate, budget=budget, component_pools=component_pools, perf_model=perf_model)
    # --- END MODIFIED ---
    
    toolbox.register("mate", tools.cxTwoPoint)
    toolbox.register("mutate", tools.mutUniformInt, 
                     low=[-1]*8, 
                     up=[
                         len(component_pools['cpus']) - 1,
                         len(component_pools['motherboards']) - 1,
                         len(component_pools['rams']) - 1,
                         len(component_pools['cpu_coolers']) - 1,
                         len(component_pools['cases']) - 1,
                         len(component_pools['psus']) - 1,
                         len(component_pools['gpus']) - 1,
                         len(component_pools['storage']) - 1
                     ], 
                     indpb=0.1)
    toolbox.register("select", tools.selTournament, tournsize=3)

    # --- 4c. Run the Algorithm ---
    # Check if perf_model is loaded first
    if perf_model is None:
        print("Error: Performance model is not loaded. Cannot run optimizer.")
        return None

    population = toolbox.population(n=50)
    hof = tools.HallOfFame(1)
    
    algorithms.eaSimple(
        population,
        toolbox,
        cxpb=0.7,
        mutpb=0.2,
        ngen=30,
        halloffame=hof,
        verbose=True # Set to False for production
    )

    # --- 4d. Get the Best Build ---
    if not hof or hof[0].fitness.values[0] <= 1: # Modified this check
        return None # No valid build was found
        
    best_individual = hof[0]
    best_fitness = best_individual.fitness.values[0]

    try:
        cpu = component_pools['cpus'][best_individual[0]]
        mobo = component_pools['motherboards'][best_individual[1]]
        ram = component_pools['rams'][best_individual[2]]
        cooler = component_pools['cpu_coolers'][best_individual[3]]
        case = component_pools['cases'][best_individual[4]]
        psu = component_pools['psus'][best_individual[5]]
        gpu_idx = best_individual[6]
        gpu = component_pools['gpus'][gpu_idx] if gpu_idx != -1 else None
        storage_idx = best_individual[7]
        storage = [component_pools['storage'][storage_idx]] if storage_idx != -1 else []
        
        build_schema = schemas.PCBuild(
            cpu=schemas.CPU.model_validate(cpu),
            motherboard=schemas.Motherboard.model_validate(mobo),
            ram=schemas.RAM.model_validate(ram),
            cpu_cooler=schemas.CPUCooler.model_validate(cooler),
            case=schemas.Case.model_validate(case),
            psu=schemas.PSU.model_validate(psu),
            gpu=schemas.GPU.model_validate(gpu) if gpu else None,
            storage=[schemas.Storage.model_validate(s) for s in storage]
        )
        
        return {
            "best_build": build_schema,
            "predicted_score": best_fitness,
            "report": checker.check_build(build_schema)
        }
        
    except Exception as e:
        print(f"Error assembling final build: {e}")
        return None