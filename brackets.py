import random


def next_power_of_two(n):
    p = 1
    while p < n:
        p *= 2
    return p


def round_name(size):
    return {
        64: "1/32 финала",
        32: "1/16 финала",
        16: "1/8 финала",
        8: "1/4 финала",
        4: "Полуфинал",
        2: "Финал",
    }.get(size, f"Раунд ({size})")


def make_match(a=None, b=None, *, a_ready=False, b_ready=False, a_source=None, b_source=None, best_of=3):
    match = {
        "a": a,
        "b": b,
        "winner": None,
        "a_ready": a_ready,
        "b_ready": b_ready,
        "resolved": False,
        "best_of": best_of,
        "score_a": None,
        "score_b": None,
    }
    if a_source is not None:
        match["a_source"] = a_source
    if b_source is not None:
        match["b_source"] = b_source
    refresh_match(match, a, b, a_ready, b_ready, force=True)
    return match


def refresh_match(match, a, b, a_ready, b_ready, *, force=False):
    changed = force or any(
        (
            match.get("a") != a,
            match.get("b") != b,
            bool(match.get("a_ready")) != a_ready,
            bool(match.get("b_ready")) != b_ready,
        )
    )
    match["a"], match["b"] = a, b
    match["a_ready"], match["b_ready"] = a_ready, b_ready
    if changed:
        match["winner"] = None
        match["resolved"] = False
        match["score_a"] = None
        match["score_b"] = None

    if not (a_ready and b_ready):
        match["winner"] = None
        match["resolved"] = False
        match["score_a"] = None
        match["score_b"] = None
    elif a is None or b is None:
        match["winner"] = b if a is None else a
        match["resolved"] = True
    elif match.get("winner") not in (a, b):
        match["winner"] = None
        match["resolved"] = False
        match["score_a"] = None
        match["score_b"] = None
    else:
        match["resolved"] = True


def feeder(bracket, round_index, match_index, outcome="winner"):
    return {
        "bracket": bracket,
        "round": round_index,
        "match": match_index,
        "outcome": outcome,
    }


def seeded_slots(teams, shuffle=random.shuffle):
    names = list(teams)
    shuffle(names)
    size = next_power_of_two(len(names))
    bye_count = size - len(names)
    pairs = []
    for _ in range(bye_count):
        team = names.pop()
        pair = [team, None]
        shuffle(pair)
        pairs.append(pair)
    while names:
        pairs.append([names.pop(), names.pop()])
    shuffle(pairs)
    return [slot for pair in pairs for slot in pair]


def build_upper_rounds(teams, *, prefix="", shuffle=random.shuffle, best_of=3):
    slots = seeded_slots(teams, shuffle=shuffle)
    rounds = []
    matches = [
        make_match(slots[i], slots[i + 1], a_ready=True, b_ready=True, best_of=best_of)
        for i in range(0, len(slots), 2)
    ]
    rounds.append({"name": prefix + round_name(len(slots)), "matches": matches})
    previous_count = len(matches)
    round_index = 1
    while previous_count > 1:
        matches = []
        for match_index in range(previous_count // 2):
            matches.append(
                make_match(
                    a_source=feeder("upper", round_index - 1, match_index * 2),
                    b_source=feeder("upper", round_index - 1, match_index * 2 + 1),
                    best_of=best_of,
                )
            )
        rounds.append({"name": prefix + round_name(previous_count), "matches": matches})
        previous_count = len(matches)
        round_index += 1
    return rounds


def build_lower_rounds(upper_rounds, *, best_of=3):
    lower = []
    upper_match_count = len(upper_rounds[0]["matches"])
    if upper_match_count == 1:
        sources = [(feeder("upper", 0, 0), feeder("upper", 0, 0, "loser"))]
        lower.append(_source_round("Гранд-финал", sources, best_of))
        return lower

    sources = [
        (feeder("upper", 0, i * 2, "loser"), feeder("upper", 0, i * 2 + 1, "loser"))
        for i in range(upper_match_count // 2)
    ]
    lower.append(_source_round("Нижняя: раунд 1", sources, best_of))

    for upper_index in range(1, len(upper_rounds)):
        previous = len(lower) - 1
        count = len(upper_rounds[upper_index]["matches"])
        sources = [
            (feeder("lower", previous, i), feeder("upper", upper_index, i, "loser"))
            for i in range(count)
        ]
        lower.append(_source_round(f"Нижняя: раунд {len(lower) + 1}", sources, best_of))
        if upper_index < len(upper_rounds) - 1:
            previous = len(lower) - 1
            sources = [
                (feeder("lower", previous, i * 2), feeder("lower", previous, i * 2 + 1))
                for i in range(count // 2)
            ]
            lower.append(_source_round(f"Нижняя: раунд {len(lower) + 1}", sources, best_of))

    lower.append(
        _source_round(
            "Гранд-финал",
            [(feeder("upper", len(upper_rounds) - 1, 0), feeder("lower", len(lower) - 1, 0))],
            best_of,
        )
    )
    return lower


def _source_round(name, sources, best_of=3):
    return {
        "name": name,
        "matches": [
            make_match(a_source=a_source, b_source=b_source, best_of=best_of)
            for a_source, b_source in sources
        ],
    }


def parse_score(raw, best_of):
    if best_of not in (1, 3, 5):
        raise ValueError("Доступны только BO1, BO3 и BO5.")
    parts = raw.strip().replace("-", ":").split(":")
    if len(parts) != 2:
        raise ValueError("Счёт нужно ввести в формате 2:1.")
    try:
        score_a, score_b = (int(part.strip()) for part in parts)
    except ValueError as exc:
        raise ValueError("Счёт должен состоять из целых чисел.") from exc
    wins_needed = best_of // 2 + 1
    if min(score_a, score_b) < 0 or max(score_a, score_b) != wins_needed or min(score_a, score_b) >= wins_needed:
        raise ValueError(f"Недопустимый итоговый счёт для BO{best_of}.")
    return score_a, score_b


def parse_score_entry(raw, default_best_of):
    value = raw.strip()
    best_of = default_best_of
    if value.upper().startswith("BO"):
        try:
            prefix, value = value.split(maxsplit=1)
            best_of = int(prefix[2:])
        except (ValueError, IndexError) as exc:
            raise ValueError("Используйте формат BO5 3:1 или просто 3:1.") from exc
    score_a, score_b = parse_score(value, best_of)
    return best_of, score_a, score_b


def validate_saved_result(match):
    best_of = int(match.get("best_of", 3))
    if best_of not in (1, 3, 5):
        raise ValueError("Матч содержит неизвестный BO-формат.")
    score_a, score_b = match.get("score_a"), match.get("score_b")
    winner = match.get("winner")
    if score_a is None and score_b is None:
        return
    if score_a is None or score_b is None:
        raise ValueError("В матче указан неполный счёт.")
    parsed_a, parsed_b = parse_score(f"{score_a}:{score_b}", best_of)
    expected = match.get("a") if parsed_a > parsed_b else match.get("b")
    if winner != expected:
        raise ValueError("Счёт матча не совпадает с победителем.")


def _source_value(source, brackets):
    source_match = brackets[source["bracket"]][source["round"]]["matches"][source["match"]]
    if not source_match.get("resolved"):
        return None, False
    if source.get("outcome", "winner") == "winner":
        return source_match.get("winner"), True
    a, b, winner = source_match.get("a"), source_match.get("b"), source_match.get("winner")
    loser = b if winner == a else a if winner == b else None
    return loser, True


def sync_brackets(upper_rounds, lower_rounds=None):
    brackets = {"upper": upper_rounds, "lower": lower_rounds or []}
    for bracket_name in ("upper", "lower"):
        for round_data in brackets[bracket_name]:
            for match in round_data["matches"]:
                values = []
                for slot in ("a", "b"):
                    source = match.get(f"{slot}_source")
                    if source is None:
                        values.append((match.get(slot), bool(match.get(f"{slot}_ready"))))
                    else:
                        values.append(_source_value(source, brackets))
                refresh_match(match, values[0][0], values[1][0], values[0][1], values[1][1])
