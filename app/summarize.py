def summarize(note, ask_model):
    prompt = f"Rewrite in plain language. Keep the dose exact: {note}"
    return ask_model(prompt).strip()
