"""
Pydantic schemas (API Data Models)
"""
from pydantic import BaseModel
from typing import List, Optional, Literal, Dict, Any
from datetime import datetime
from uuid import uuid4

# --- FIX 6: Import all our new Enums ---
from .constants import (
    StorageType, FormFactor, PerformanceTier, RAMType, CPUCoolerType,
    PSUFormFactor, PSUEfficiency, PSUModular, CaseAirflow
)

# --- Component Base Models (for data transfer) ---

class CPU(BaseModel):
    id: str
    name: str
    manufacturer: str
    socket: str
    tdp: int  
    max_power_draw: Optional[int] = None 
    cores: int
    threads: int
    base_clock: float
    boost_clock: Optional[float] = None
    supported_ram_types: List[RAMType]
    max_ram_speed: int
    integrated_graphics: bool
    release_year: int
    tier: PerformanceTier
    # --- NEW FIELDS ---
    price: float
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

class Motherboard(BaseModel):
    id: str
    name: str
    manufacturer: str
    socket: str
    chipset: str
    form_factor: List[FormFactor]
    supported_ram_types: List[RAMType]
    max_ram_speed: int
    ram_slots: int
    max_ram: int
    m2_slots: int
    sata_ports: int
    pcie_slots: Dict[str, int]
    wifi: bool
    release_year: int
    # --- NEW FIELDS ---
    price: float
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

class GPU(BaseModel):
    id: str
    name: str
    manufacturer: str
    series: str
    vram: int
    vram_type: str
    base_clock: int
    boost_clock: int
    max_power_draw: int
    pcie_interface: str
    length_mm: Optional[int] = None
    slots: float
    power_connectors: List[Literal["6-pin", "8-pin", "12VHPWR"]]
    release_year: int
    tier: PerformanceTier

    # --- NEW FIELDS ---
    price: float
    description: Optional[str] = None

    @property
    def length(self) -> Optional[int]:
        return self.length_mm
        
    class Config:
        from_attributes = True

class PSU(BaseModel):
    id: str
    name: str
    manufacturer: str
    wattage: int
    efficiency_rating: PSUEfficiency
    modular: PSUModular
    form_factor: PSUFormFactor
    available_connectors: Dict[str, int]
    release_year: int
    # --- NEW FIELDS ---
    price: float
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

class RAM(BaseModel):
    id: str
    name: str
    manufacturer: str
    type: RAMType
    speed: int
    capacity: int
    modules: int
    cas_latency: int
    voltage: float
    rgb: bool
    release_year: int
    # --- NEW FIELDS ---
    price: float
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

class Case(BaseModel):
    id: str
    name: str
    manufacturer: str
    # --- THIS IS THE FIX ---
    form_factor: List[str] # Was List[str]
    # --- END FIX ---
    motherboard_support: List[FormFactor]
    psu_support: List[PSUFormFactor]
    max_gpu_length: int
    max_cpu_cooler_height: int
    included_fans: int
    max_fans: int
    radiator_support: List[int]
    tempered_glass: bool
    rgb: bool
    release_year: int
    airflow_rating: CaseAirflow
    # --- NEW FIELDS ---
    price: float
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

class CPUCooler(BaseModel):
    id: str
    name: str
    manufacturer: str
    type: CPUCoolerType
    height: int
    radiator_size: Optional[int] = None
    tdp_rating: int
    fan_size: int
    fan_count: int
    socket_support: List[str]
    rgb: bool
    release_year: int
    # --- NEW FIELDS ---
    price: float
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

class Storage(BaseModel):
    id: str
    name: str
    manufacturer: str
    type: StorageType
    capacity_gb: int
    read_speed: int
    write_speed: int
    release_year: int
    # --- NEW FIELDS ---
    price: float
    description: Optional[str] = None
    
    class Config:
        from_attributes = True

# --- Build & Report Models (for API) ---

class PCBuild(BaseModel):
    """API model for receiving a build check request."""
    build_id: str = str(uuid4())
    name: Optional[str] = None
    cpu: CPU
    motherboard: Motherboard
    cpu_cooler: CPUCooler
    gpu: Optional[GPU] = None
    psu: PSU
    ram: RAM
    case: Case
    storage: List[Storage] = []
    timestamp: datetime = datetime.now()


class Issue(BaseModel):
    level: Literal["ERROR", "WARNING", "INFO"]
    category: str
    message: str
    components: List[str] = []
    explanation: str
    fix_suggestion: str
    llm_explanation: Optional[str] = None


class CompatibilityReport(BaseModel):
    build_id: str
    timestamp: datetime = datetime.now()
    overall_status: Literal["pass", "warnings", "fail"]
    summary: str
    issues: List[Issue] = []
    total_power_draw: int
    recommended_psu_wattage: int