def format_dose(amount, unit, times_per_day):
    how_often = {1: "once daily", 2: "twice daily"}
    return f"{amount} {unit} {how_often[times_per_day]}"
