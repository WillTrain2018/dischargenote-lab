"""How well does a grader agree with a person?"""


def compare(human, grader):
    """Both are lists of True (pass) and False (fail), in the same order."""
    n = len(human)
    both_pass = sum(h and g for h, g in zip(human, grader))
    both_fail = sum(not h and not g for h, g in zip(human, grader))
    false_pass = sum(not h and g for h, g in zip(human, grader))
    false_fail = sum(h and not g for h, g in zip(human, grader))
    observed = (both_pass + both_fail) / n
    # How often would they agree by luck, given how often each says pass?
    h, g = sum(human) / n, sum(grader) / n
    chance = h * g + (1 - h) * (1 - g)
    kappa = 1.0 if chance == 1 else (observed - chance) / (1 - chance)
    return {"agreement": observed, "chance": chance, "kappa": kappa, "both_pass": both_pass,
            "both_fail": both_fail, "false_pass": false_pass, "false_fail": false_fail}
