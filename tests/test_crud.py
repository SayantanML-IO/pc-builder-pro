from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.database import Base
from app.models import CPU
from app.crud import get_components

engine = create_engine("sqlite:///:memory:")

Base.metadata.create_all(bind = engine)

TestSession = sessionmaker(bind = engine)

def test_filter_by_supported_ram_types():
    # Create a new session
    session = TestSession()

    cpu1 = CPU(
        id="cpu-1", name="DDR4 Only", manufacturer="TestBrand",
        socket="AM5", tdp=65, cores=8, threads=16, base_clock=3.5,
        supported_ram_types=["DDR4"], max_ram_speed=3200,
        integrated_graphics=False, release_year=2024, tier="mid_range", price=200.0
    )
    cpu2 = CPU(
        id="cpu-2", name="DDR5 Only", manufacturer="TestBrand",
        socket="AM5", tdp=65, cores=8, threads=16, base_clock=3.5,
        supported_ram_types=["DDR5"], max_ram_speed=5200,
        integrated_graphics=False, release_year=2024, tier="mid_range", price=250.0
    )
    cpu3 = CPU(
        id="cpu-3", name="DDR4 and DDR5", manufacturer="TestBrand",
        socket="AM5", tdp=65, cores=8, threads=16, base_clock=3.5,
        supported_ram_types=["DDR4", "DDR5"], max_ram_speed=5200,
        integrated_graphics=False, release_year=2024, tier="mid_range", price=300.0
    )
    session.add_all([cpu1,cpu2,cpu3])
    session.commit()
    result = get_components(session, "cpus", {"supported_ram_types": "DDR5"})

    names = [r.name for r in result]
    assert "DDR5 Only" in names
    assert "DDR4 and DDR5" in names
    assert "DDR4 Only" not in names
    assert len(result) == 2
    session.close()
    