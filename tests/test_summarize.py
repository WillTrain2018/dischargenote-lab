from app.summarize import summarize

def test_summarize_without_a_real_model():
    prompts = []

    def fake_model(prompt):
        prompts.append(prompt)
        return "  Take 25 mg twice daily.  "

    answer = summarize("Metoprolol 25 mg twice daily", fake_model)

    assert answer == "Take 25 mg twice daily."      # our code trimmed it
    assert "25 mg twice daily" in prompts[0]        # our code sent the note
