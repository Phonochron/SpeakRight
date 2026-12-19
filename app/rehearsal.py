"""Local helpers for the rehearsal workspace."""
from dataclasses import dataclass
import re
from unicodedata import normalize

WORD = re.compile(r"[^\W_]+(?:['’][^\W_]+)*", re.UNICODE)
MAX_SCRIPT_WORDS = 650


def words(text):
    return WORD.findall(normalize("NFKC", text).replace("’", "'").casefold())


def vocabulary(text):
    items = list(dict.fromkeys(" ".join(item.split()) for item in re.split("[,;\n]", text) if item.strip()))
    if len(items) > 16 or sum(len(x) for x in items) > 220:
        raise ValueError("Use up to 16 terms and 220 characters in total.")
    return tuple(items)


def prepare_decoder(terms):
    from inference import processor, transcribe

    prompt = None
    if terms:
        prompt = processor.get_prompt_ids(", ".join(terms) + ".", return_tensors="pt")
        if len(prompt) > 100:
            raise ValueError("The vocabulary uses too many model tokens. Shorten the list.")
    return lambda audio: transcribe(audio, prompt_ids=prompt)


@dataclass(frozen=True)
class Edit:
    kind: str
    reference: str
    recognized: str


def compare(script, transcript):
    """Compute word alignment using minimum edit distance with stable tie breaking."""
    a, b = words(script), words(transcript)
    if max(len(a), len(b)) > MAX_SCRIPT_WORDS:
        raise ValueError(f"Compare up to {MAX_SCRIPT_WORDS} words at a time.")
    costs = [list(range(len(b)+1))]
    for i, src in enumerate(a, 1):
        row = [i]
        for j, got in enumerate(b, 1):
            row.append(min(costs[-1][j]+1, row[-1]+1, costs[-1][j-1]+(src != got)))
        costs.append(row)
    result = []
    i, j = len(a), len(b)
    while i or j:
        if i and j and costs[i][j] == costs[i-1][j-1]+(a[i-1] != b[j-1]):
            result.append(Edit("Match" if a[i-1] == b[j-1] else "Changed", a[i-1], b[j-1]))
            i, j = i-1, j-1
        elif i and costs[i][j] == costs[i-1][j]+1:
            result.append(Edit("Missing", a[i-1], ""))
            i -= 1
        else:
            result.append(Edit("Extra", "", b[j-1]))
            j -= 1
    return list(reversed(result))
