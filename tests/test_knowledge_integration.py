"""Check actual knowledge queries through the existing embedded Prolog bridge."""

from config import BASE_DIR
from services.prolog import PrologService


def test_knowledge_loaded_through_existing_service():
    service = PrologService(BASE_DIR / "knowledge")
    assert service.check_connection()
    # Test the loaded engine with fixed developer-authored queries only.
    engine = service._get_engine()
    rows = list(engine.query("findall(D, disease(D, _, _), Ds), length(Ds, Count)"))
    assert rows[0]["Count"] == 15
    rows = list(engine.query("disease_tests(hepatitis_a, Tests)"))
    assert rows[0]["Tests"] == ["anti_hav_igm", "liver_biochemistry_panel"]
    rows = list(engine.query("inherited_slot(disease(measles), safety_status, Status, _)"))
    assert rows[0]["Status"] == "unknown"


def test_inference_through_existing_service():
    service = PrologService(BASE_DIR / "knowledge")
    assert service.check_connection()
    engine = service._get_engine()
    rows = list(engine.query(
        "findall(Status, (inference_report(case{}, R), "
        "get_dict(status, R, Status)), Statuses)"
    ))
    assert rows[0]["Statuses"] == ["insufficient_data"]


def test_missing_inference_dependency_rejected_before_consult(tmp_path):
    import pytest
    from services.prolog import PrologUnavailableError

    for name in ("facts.pl", "rules.pl", "frames.pl"):
        (tmp_path / name).write_text("% empty fixture\n", encoding="utf-8")
    with pytest.raises(PrologUnavailableError) as error:
        PrologService(tmp_path).check_connection()
    assert isinstance(error.value.__cause__, FileNotFoundError)
