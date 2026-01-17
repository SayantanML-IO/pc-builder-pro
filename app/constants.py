"""
app/constants.py
Defines enumerations (Enums) for the application.
This provides a single source of truth for string literals,
preventing bugs from typos or case-sensitivity.
"""
from enum import Enum

class StorageType(str, Enum):
    M2_NVME = "M.2 NVMe"
    SATA_SSD = "SATA SSD"
    SATA_HDD = "SATA HDD"

class FormFactor(str, Enum):
    ATX = "ATX"
    MICRO_ATX = "Micro-ATX"
    MINI_ITX = "Mini-ITX"
    E_ATX = "E-ATX"

class PSUFormFactor(str, Enum):
    ATX = "ATX"
    SFX = "SFX"
    SFX_L = "SFX-L"

class PerformanceTier(str, Enum):
    ENTRY = "Entry"
    MID_RANGE = "Mid-Range"
    HIGH_END = "High-End"
    ULTRA = "Ultra"
    
class RAMType(str, Enum):
    DDR4 = "DDR4"
    DDR5 = "DDR5"
    
class CPUCoolerType(str, Enum):
    AIR = "Air"
    AIO = "AIO"

class PSUEfficiency(str, Enum):
    PLUS = "80+"
    PLUS_WHITE = "80+ White"
    PLUS_BRONZE = "80+ Bronze"
    PLUS_SILVER = "80+ Silver"
    PLUS_GOLD = "80+ Gold"
    PLUS_PLATINUM = "80+ Platinum"
    PLUS_TITANIUM = "80+ Titanium"

class PSUModular(str, Enum):
    FULL = "Full-Modular"
    SEMI = "Semi-Modular"
    NON = "Non-Modular"

class CaseAirflow(str, Enum):
    HIGH = "High"
    MEDIUM = "Medium"
    LOW = "Low"