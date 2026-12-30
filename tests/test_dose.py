from app.dose import format_dose

def test_twice_daily():
    assert format_dose(25, "mg", 2) == "25 mg twice daily"

def test_once_daily():
    assert format_dose(5, "mg", 1) == "5 mg once daily"
