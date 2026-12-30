def confusion(human: list[bool], judge: list[bool]) -> dict[str, int]:
    if len(human) != len(judge):
        raise ValueError("human and judge must label the same items")
    pairs = list(zip(human, judge))
    return {"tp": sum(h and j for h, j in pairs), "fn": sum(h and not j for h, j in pairs),
            "fp": sum(not h and j for h, j in pairs), "tn": sum(not h and not j for h, j in pairs)}


def tpr(c: dict[str, int]) -> float:
    """True positive rate: of the answers we passed, hiow many did the judge pass too?"""
    return c["tp"] / (c["tp"] + c["fn"]) if c["tp"] + c["fn"] else float("nan")

def tnr(c: dict[str, int]) -> float:
    """True negative rate: of the answers we failed, how many did the judge catch? Usually the weak one."""
    return c["tn"] / (c["tn"] + c["fp"]) if c["tn"] + c["fp"] else float("nan")


def agreement(c: dict[str, int]) -> float:
    """Raw % agreement. Misleading when most answers pass: a judge that ALWAYS says pass scores high."""
    total = sum(c.values())
    return (c["tp"] + c["tn"]) / total if total else float("nan")


