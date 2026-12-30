def normalize_pattern(pattern: str) -> str:
    normalized = pattern.upper()

    if not 2 <= len(normalized) <= 20:
        raise ValueError("Pattern must be 2 to 20 characters long.")

    if any(char != "*" and not "A" <= char <= "Z" for char in normalized):
        raise ValueError("Pattern can contain only letters and *.")

    has_letter = any("A" <= char <= "Z" for char in normalized)
    if "*" not in normalized or not has_letter:
        raise ValueError("Pattern must include at least one letter and one *.")

    return normalized


def matches(word: str, pattern: str) -> bool:
    normalized_word = word.upper()
    return len(normalized_word) == len(pattern) and all(
        expected == "*" or expected == actual
        for actual, expected in zip(normalized_word, pattern)
    )
