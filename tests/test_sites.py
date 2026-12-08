"""Tests for canonical site resolution."""

from __future__ import annotations

from trialmap.sites import resolve_sites


def test_identical_names_merge() -> None:
    rows = [
        {"trial_id": "NCT1", "facility": "Memorial Sloan Kettering", "city": "New York", "country": "United States", "lat": 40.764, "lon": -73.956, "status": "RECRUITING"},
        {"trial_id": "NCT2", "facility": "Memorial Sloan Kettering", "city": "New York", "country": "United States", "lat": 40.764, "lon": -73.956, "status": "COMPLETED"},
    ]
    sites, links = resolve_sites(rows)
    assert len(sites) == 1
    assert sites[0]["merged_count"] == 2
    assert len(links) == 2


def test_mayo_clinic_rochester_merges() -> None:
    # Build >200 filler tokens with freq 3 so "mayo" (freq 2) is a rare token
    filler = [
        {"trial_id": f"F{i}_{j}", "facility": f"Common Token{i} Hospital", "city": "Other", "country": "US", "lat": 10.0, "lon": 10.0, "status": "RECRUITING"}
        for i in range(205)
        for j in range(3)
    ]
    rows = filler + [
        {"trial_id": "NCT1", "facility": "Mayo Clinic", "city": "Rochester", "country": "United States", "lat": 44.0225, "lon": -92.4669, "status": "RECRUITING"},
        {"trial_id": "NCT2", "facility": "Mayo Clinic Rochester", "city": "Rochester", "country": "United States", "lat": 44.0226, "lon": -92.4670, "status": "RECRUITING"},
    ]
    sites, _ = resolve_sites(rows)
    rochester = [s for s in sites if s["city"] == "Rochester"]
    assert len(rochester) == 1
    assert rochester[0]["merged_count"] == 2


def test_childrens_vs_university_stay_distinct() -> None:
    rows = [
        {"trial_id": "NCT1", "facility": "Boston Children's Hospital", "city": "Boston", "country": "United States", "lat": 42.337, "lon": -71.105, "status": "RECRUITING"},
        {"trial_id": "NCT2", "facility": "Boston University Medical Center", "city": "Boston", "country": "United States", "lat": 42.337, "lon": -71.105, "status": "RECRUITING"},
    ]
    sites, _ = resolve_sites(rows)
    assert len(sites) == 2


def test_missing_coordinates_still_resolve() -> None:
    rows = [
        {"trial_id": "NCT1", "facility": "Dana-Farber Cancer Institute", "city": "Boston", "country": "United States", "lat": None, "lon": None, "status": "RECRUITING"},
        {"trial_id": "NCT2", "facility": "Dana-Farber Cancer Institute", "city": "Boston", "country": "United States", "lat": 42.337, "lon": -71.108, "status": "COMPLETED"},
    ]
    sites, _ = resolve_sites(rows)
    assert len(sites) == 1
    assert sites[0]["location"] == {"lat": 42.337, "lon": -71.108}


def test_same_name_different_cities_stay_distinct() -> None:
    rows = [
        {"trial_id": "NCT1", "facility": "City Hospital", "city": "Boston", "country": "United States", "lat": 42.36, "lon": -71.06, "status": "RECRUITING"},
        {"trial_id": "NCT2", "facility": "City Hospital", "city": "Chicago", "country": "United States", "lat": 41.88, "lon": -87.63, "status": "RECRUITING"},
    ]
    sites, _ = resolve_sites(rows)
    assert len(sites) == 2
