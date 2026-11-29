"""Project original VM rows for one class builder without including its parsed answer."""


def project(rows, first, last, card_id, focus, origin):
    selected = [r for r in rows if first <= r["line"] <= last]
    if [r["line"] for r in selected] != list(range(first,last+1)) or not first <= focus <= last:
        raise ValueError("Missing or ambiguous VM rows around class builder")
    section = f"SECTION 1 original lines {first}-{last}\n"
    section += "\n".join(f"{r['line']} | {r['text']}" for r in selected)
    payload = {"tool":"disassemble_python","card_id":card_id,"focus_lines":[focus],
               "focus_origin":origin,"code":section}
    return payload, selected
