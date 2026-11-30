import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from app.crud import get_components
from app.database import Base
from app.models import CPU, Motherboard


@pytest.fixture
def session():
    engine = create_engine("sqlite:///:memory:")
    Base.metadata.create_all(bind=engine)
    s = sessionmaker(bind=engine)()
    yield s
    s.close()


def make_cpu(id, name, rams, socket="AM5", price=200.0):
    return CPU(
        id=id,
        name=name,
        manufacturer="TestBrand",
        socket=socket,
        tdp=65,
        cores=8,
        threads=16,
        base_clock=3.5,
        supported_ram_types=rams,
        max_ram_speed=5200,
        integrated_graphics=False,
        release_year=2024,
        tier="mid_range",
        price=price,
    )


def make_motherboard(id, name, form_factor, socket="AM5"):
    return Motherboard(
        id=id,
        name=name,
        manufacturer="TestBrand",
        socket=socket,
        chipset="B650",
        form_factor=form_factor,
        supported_ram_types=["DDR5"],
        max_ram_speed=6000,
        ram_slots=4,
        max_ram=128,
        m2_slots=2,
        sata_ports=4,
        pcie_slots=["PCIe 4.0 x16"],
        wifi=True,
        release_year=2024,
        price=180.0,
    )


def test_filter_by_supported_ram_types_ddr5(session):
    session.add_all([
        make_cpu("cpu-1", "DDR4 Only", ["DDR4"]),
        make_cpu("cpu-2", "DDR5 Only", ["DDR5"], price=250.0),
        make_cpu("cpu-3", "DDR4 and DDR5", ["DDR4", "DDR5"], price=300.0),
    ])
    session.commit()

    result = get_components(session, "cpus", {"supported_ram_types": "DDR5"})

    assert {r.name for r in result} == {"DDR5 Only", "DDR4 and DDR5"}


def test_filter_by_supported_ram_types_ddr4(session):
    session.add_all([
        make_cpu("cpu-1", "DDR4 Only", ["DDR4"]),
        make_cpu("cpu-2", "DDR5 Only", ["DDR5"], price=250.0),
        make_cpu("cpu-3", "DDR4 and DDR5", ["DDR4", "DDR5"], price=300.0),
    ])
    session.commit()

    result = get_components(session, "cpus", {"supported_ram_types": "DDR4"})

    assert {r.name for r in result} == {"DDR4 Only", "DDR4 and DDR5"}


def test_filter_json_no_match_returns_empty_list(session):
    session.add_all([
        make_cpu("cpu-1", "DDR4 Only", ["DDR4"]),
        make_cpu("cpu-2", "DDR5 Only", ["DDR5"]),
    ])
    session.commit()

    result = get_components(session, "cpus", {"supported_ram_types": "DDR3"})

    assert result == []


def test_filter_json_substring_safety(session):
    session.add_all([
        make_motherboard("mb-1", "ATX Board", ["ATX"]),
        make_motherboard("mb-2", "Micro-ATX Board", ["Micro-ATX"]),
    ])
    session.commit()

    result = get_components(session, "motherboards", {"form_factor": "ATX"})

    assert {r.name for r in result} == {"ATX Board"}


def test_filter_combined_simple_and_json(session):
    session.add_all([
        make_cpu("cpu-1", "AM5 DDR5", ["DDR5"], socket="AM5"),
        make_cpu("cpu-2", "LGA1700 DDR5", ["DDR5"], socket="LGA1700"),
        make_cpu("cpu-3", "AM5 DDR4", ["DDR4"], socket="AM5"),
        make_cpu("cpu-4", "LGA1700 Both", ["DDR4", "DDR5"], socket="LGA1700"),
    ])
    session.commit()

    result = get_components(
        session, "cpus", {"socket": "AM5", "supported_ram_types": "DDR5"}
    )

    assert {r.name for r in result} == {"AM5 DDR5"}
