def normalize_specialties(value):
    """
    Normalize hospital specialty data without inventing
    or changing the actual specialty information.

    Operations:
    - Convert common separators to a single separator
    - Convert newlines to separators
    - Remove unnecessary whitespace
    - Remove empty entries
    - Remove duplicate specialties while preserving order
    """

    value = clean_text(value)

    if not value:
        return ""

    # Normalize line breaks
    value = value.replace("\r\n", "|")
    value = value.replace("\n", "|")
    value = value.replace("\r", "|")

    # Normalize common separators
    value = value.replace(";", "|")
    value = value.replace(",", "|")

    # Normalize multiple separators
    value = re.sub(r"\|+", "|", value)

    # Split into individual specialties
    specialties = []

    for item in value.split("|"):

        item = item.strip()

        # Remove escaped/newline artifacts if present
        item = item.replace("\\n", " ")
        item = re.sub(r"\s+", " ", item)

        item = item.strip(" |,;")

        if not item:
            continue

        specialties.append(item)

    # Remove duplicates while preserving original order
    unique_specialties = []
    seen = set()

    for specialty in specialties:

        # Case-insensitive duplicate detection
        key = specialty.casefold()

        if key not in seen:
            seen.add(key)
            unique_specialties.append(specialty)

    return "|".join(unique_specialties)