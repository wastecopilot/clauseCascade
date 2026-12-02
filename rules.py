"""Conservative supported schedule-float grammar, not a general legal interpreter."""
import re
WORDS=dict(zip("zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen twenty".split(),range(21)))

def explicit_float(text, days):
    # Require a bounded, affirmative allowance, not just an elapsed-time offset.
    for sentence in re.split(r"[.!?;\n]", text.lower()):
        if re.search(r"\b(no|not|never|unless|except|may|might|proposed|conditional)\b",sentence):
            continue
        m=re.search(r"\b(\d+|"+"|".join(WORDS)+r")\s+(?:calendar\s+)?days?\s+of\s+(?:approved\s+|explicit\s+)?(?:schedule\s+float|schedule\s+buffer)\s+(?:absorb|absorbs)\s+(?:the\s+)?delay\b",sentence)
        if m and (int(m[1]) if m[1].isdigit() else WORDS[m[1]])==days:
            return True
    return False

def review_extracted_buffers(p):
    nodes={c.id:c for c in p.clauses}
    for e in p.edges:
        if not e.buffer: continue
        # Only accept explicit float in source evidence for this dependency. A model-generated
        # relationship reason alone is never enough for newly extracted drafts.
        target=nodes[e.target]
        if not (explicit_float(e.reason,e.buffer) and explicit_float(target.evidence,e.buffer)):
            e.buffer=0
    return p


def unsupported_buffers(p):
    nodes={c.id:c for c in p.clauses}
    return [e for e in p.edges if e.buffer and not (explicit_float(e.reason,e.buffer) and explicit_float(nodes[e.target].evidence,e.buffer))]
