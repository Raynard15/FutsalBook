"""Algoritma pengurutan kustom (akan dikembangkan pada tahap fitur)."""


def merge_sort(items, key=lambda item: item, stats=None):
    """Merge Sort stabil; stats opsional menerima jumlah perbandingan."""
    if stats is None:
        stats = {"comparisons": 0}
    if len(items) <= 1:
        return list(items)

    middle = len(items) // 2
    left = merge_sort(items[:middle], key, stats)
    right = merge_sort(items[middle:], key, stats)
    merged = []
    i = j = 0
    while i < len(left) and j < len(right):
        stats["comparisons"] += 1
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged
