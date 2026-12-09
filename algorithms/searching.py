"""Algoritma pencarian buatan sendiri beserta metrik langkah."""


def linear_search(items, target, key=lambda item: item, match=None):
    """Cari satu item; hasil berupa (indeks, jumlah perbandingan).

    ``match`` opsional menerima (nilai_item, target), berguna untuk pencarian
    substring seperti nama pelanggan yang diketik sebagian.
    """
    comparisons = 0
    for index, item in enumerate(items):
        comparisons += 1
        value = key(item)
        found = match(value, target) if match else value == target
        if found:
            return index, comparisons
    return -1, comparisons


def linear_search_all(items, target, key=lambda item: item, match=None):
    """Cari semua item yang cocok; kembalikan (indeks_indeks, perbandingan)."""
    matches = []
    comparisons = 0
    for index, item in enumerate(items):
        comparisons += 1
        value = key(item)
        found = match(value, target) if match else value == target
        if found:
            matches.append(index)
    return matches, comparisons


def binary_search(items, target, key=lambda item: item):
    """Binary Search iteratif pada data terurut; hasil (indeks, perbandingan)."""
    low = 0
    high = len(items) - 1
    comparisons = 0
    while low <= high:
        middle = (low + high) // 2
        comparisons += 1
        value = key(items[middle])
        if value == target:
            return middle, comparisons
        if value < target:
            low = middle + 1
        else:
            high = middle - 1
    return -1, comparisons
