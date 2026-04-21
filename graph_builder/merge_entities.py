def safe_list(value):
    """
    Ensures the value is always a list of strings.
    Converts dicts into their 'name' field if present.
    """
    cleaned = []

    if not isinstance(value, list):
        return cleaned

    for item in value:
        if isinstance(item, dict):

            name = item.get("name")
            if name:
                cleaned.append(str(name))
        else:
            cleaned.append(str(item))

    return cleaned


def merge_extractions(chunk_results):
    merged = {
        "drugs": set(),
        "diseases": set(),
        "molecules": set(),
        "targets": set(),
        "side_effects": set(),
        "relationships": []
    }

    for result in chunk_results:

        merged["drugs"].update(safe_list(result.get("drugs", [])))
        merged["diseases"].update(safe_list(result.get("diseases", [])))
        merged["molecules"].update(safe_list(result.get("molecules", [])))
        merged["targets"].update(safe_list(result.get("targets", [])))
        merged["side_effects"].update(safe_list(result.get("side_effects", [])))

        if isinstance(result.get("relationships"), list):
            merged["relationships"].extend(result.get("relationships"))

    for key in ["drugs", "diseases", "molecules", "targets", "side_effects"]:
        merged[key] = list(merged[key])

    return merged