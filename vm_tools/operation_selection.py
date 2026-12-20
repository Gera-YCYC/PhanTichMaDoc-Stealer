"""Choose bounded operation facts from a static search and its linked context."""

PRIMARY_LIMIT = 4
TOTAL_LIMIT = 8
ROW_BUDGET = 4000


def fact_rows(fact):
    return {n for span in fact["ranges"]
            for n in range(span["line"], span["end_line"] + 1)}


def row_cost(record, numbers):
    return sum(len(record["lines"][n - 1]["text"]) + 50 for n in numbers)


def select_operations(record, facts, anchors, visible, context):
    """Extra slots may reuse evidence, never extend the set of retrieved lines."""
    present = visible | {row["line"] for row in context["lines"]}
    callees = [link["ranges"][1] for link in context.get("context_links", [])
               if len(link["ranges"]) >= 2]

    def priority(fact):
        call = fact["ranges"][-1]
        start, end = call["line"], call["end_line"]
        hit = any(start <= n <= end for n in anchors)
        shown = any(n in visible for n in range(start, end + 1))
        callee = any(r["line"] <= start and end <= r["end_line"] for r in callees)
        distance = min((abs(start - n) for n in anchors), default=0)
        # Additional links only fill remaining slots after the original call facts.
        return (fact.get("operation") == "field_call_argument", not hit, not shown, not callee, distance, start)

    chosen, rows, seen = [], {}, set()
    used = 0
    for fact in sorted(facts, key=priority):
        site = fact["ranges"][-1]
        if fact["fact_id"] in seen or present.isdisjoint(range(site["line"], site["end_line"] + 1)):
            continue
        numbers = fact_rows(fact)
        supplemental = fact.get("operation") == "field_call_argument"
        if (supplemental or len(chosen) >= PRIMARY_LIMIT) and numbers.difference(present, rows):
            continue
        extra = numbers.difference(rows)
        cost = row_cost(record, extra)
        if used + cost > ROW_BUDGET:
            continue
        chosen.append(fact)
        seen.add(fact["fact_id"])
        rows.update({n: record["lines"][n - 1] for n in sorted(extra)})
        used += cost
        if len(chosen) >= TOTAL_LIMIT:
            break
    return chosen, rows


def archive_operations(record, facts, chosen, present, witness):
    """Reuse the exact MIME calls proved after initial selection, without fetching more rows."""
    roles = {item["role"]: item["line"] for item in witness["roles"]}
    sites = {("mime_attach", roles["attach"]), ("mime_serialize", roles["serialize"])}
    selected = {fact["fact_id"] for fact in chosen}
    used = {number for fact in chosen for number in fact_rows(fact)}
    extra = []
    for fact in facts:
        if len(chosen) + len(extra) >= TOTAL_LIMIT:
            break
        site = fact["operation"], fact["ranges"][-1]["line"]
        if site not in sites or fact["fact_id"] in selected:
            continue
        numbers = fact_rows(fact)
        if numbers <= present and row_cost(record, used | numbers) <= ROW_BUDGET:
            extra.append(fact)
            used.update(numbers)
            selected.add(fact["fact_id"])
    return extra
