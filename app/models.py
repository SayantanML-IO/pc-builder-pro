"""
SQLAlchemy models (Database Tables)
"""
from sqlalchemy import Column, Integer, String, Float, Boolean, JSON
from .database import Base

class CPU(Base):
    __tablename__ = "cpus"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    manufacturer = Column(String)
    socket = Column(String, index=True)
    tdp = Column(Integer)
    max_power_draw = Column(Integer, nullable=True)
    cores = Column(Integer)
    threads = Column(Integer)
    base_clock = Column(Float)
    boost_clock = Column(Float, nullable=True)
    supported_ram_types = Column(JSON) 
    max_ram_speed = Column(Integer)
    integrated_graphics = Column(Boolean)
    release_year = Column(Integer)
    tier = Column(String) 
    price = Column(Float)
    description = Column(String, nullable=True)

class Motherboard(Base):
    __tablename__ = "motherboards"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    manufacturer = Column(String)
    socket = Column(String, index=True)
    chipset = Column(String)
    form_factor = Column(JSON) # User's file already had this
    supported_ram_types = Column(JSON)
    max_ram_speed = Column(Integer)
    ram_slots = Column(Integer)
    max_ram = Column(Integer)
    m2_slots = Column(Integer) 
    sata_ports = Column(Integer)
    pcie_slots = Column(JSON)
    wifi = Column(Boolean)
    release_year = Column(Integer)
    price = Column(Float)
    description = Column(String, nullable=True)

class GPU(Base):
    __tablename__ = "gpus"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    manufacturer = Column(String)
    series = Column(String)
    vram = Column(Integer)
    vram_type = Column(String)
    base_clock = Column(Integer)
    boost_clock = Column(Integer)
    max_power_draw = Column(Integer)
    pcie_interface = Column(String)
    length_mm = Column(Integer, nullable=True) # User's file already had this
    slots = Column(Float)
    power_connectors = Column(JSON) # User's file already had this
    release_year = Column(Integer)
    tier = Column(String) # User's file already had this
    price = Column(Float)
    description = Column(String, nullable=True)

class PSU(Base):
    __tablename__ = "psus"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    manufacturer = Column(String)
    wattage = Column(Integer)
    efficiency_rating = Column(String)
    modular = Column(String) # User's file already had this
    form_factor = Column(String)
    available_connectors = Column(JSON) # User's file already had this
    release_year = Column(Integer)
    price = Column(Float)
    description = Column(String, nullable=True)

class RAM(Base):
    __tablename__ = "rams"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    manufacturer = Column(String)
    type = Column(String)
    speed = Column(Integer)
    capacity = Column(Integer)
    modules = Column(Integer)
    cas_latency = Column(Integer)
    voltage = Column(Float)
    rgb = Column(Boolean)
    release_year = Column(Integer)
    price = Column(Float)
    description = Column(String, nullable=True)

class Case(Base):
    __tablename__ = "cases"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    manufacturer = Column(String)
    form_factor = Column(JSON)
    motherboard_support = Column(JSON)
    max_gpu_length = Column(Integer) # User's file already had this
    max_cpu_cooler_height = Column(Integer) # User's file already had this
    psu_support = Column(JSON)
    radiator_support = Column(JSON) # User's file already had this
    included_fans = Column(Integer)
    max_fans = Column(Integer)
    tempered_glass = Column(Boolean)
    rgb = Column(Boolean)
    release_year = Column(Integer)
    airflow_rating = Column(String)
    price = Column(Float)
    description = Column(String, nullable=True)

class CPUCooler(Base):
    __tablename__ = "cpu_coolers"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    manufacturer = Column(String)
    type = Column(String)
    height = Column(Integer) # User's file already had this
    radiator_size = Column(Integer, nullable=True) # User's file already had this
    tdp_rating = Column(Integer)
    fan_size = Column(Integer)
    fan_count = Column(Integer)
    socket_support = Column(JSON)
    rgb = Column(Boolean)
    release_year = Column(Integer)
    price = Column(Float)
    description = Column(String, nullable=True)

class Storage(Base):
    __tablename__ = "storage"
    id = Column(String, primary_key=True, index=True)
    name = Column(String, index=True)
    manufacturer = Column(String)
    type = Column(String)
    capacity_gb = Column(Integer)
    read_speed = Column(Integer)
    write_speed = Column(Integer)
    release_year = Column(Integer)
    price = Column(Float)
    description = Column(String, nullable=True)

class PerformanceBenchmark(Base):
    """
    New table for ML training data.
    Maps system specs to a performance score (e.g., TimeSpy).
    """
    __tablename__ = "performance_benchmarks"
    id = Column(Integer, primary_key=True, index=True)
    cpu_cores = Column(Integer)
    cpu_threads = Column(Integer)
    cpu_boost_clock = Column(Float)
    gpu_vram = Column(Integer)
    gpu_boost_clock = Column(Integer)
    ram_capacity = Column(Integer)
    ram_speed = Column(Integer)
    timespy_score = Column(Integer)