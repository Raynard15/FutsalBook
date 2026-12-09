"""Algoritma pengurutan kustom (akan dikembangkan pada tahap fitur)."""


def merge_sort(items, key=lambda item: item, stats=None, reverse=False):
    """Merge Sort stabil; stats mencatat comparisons dan steps secara in-place."""
    if stats is None:
        stats = {"comparisons": 0, "steps": 0}
    else:
        stats.setdefault("comparisons", 0)
        stats.setdefault("steps", 0)
    if len(items) <= 1:
        return list(items)

    middle = len(items) // 2
    left = merge_sort(items[:middle], key, stats)
    right = merge_sort(items[middle:], key, stats)
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        stats["comparisons"] += 1
        stats["steps"] += 1
        left_key = key(left[i])
        right_key = key(right[j])
        take_left = left_key >= right_key if reverse else left_key <= right_key
        if take_left:
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged
