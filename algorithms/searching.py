"""Pencarian linear kustom dengan pencatatan jumlah perbandingan."""


def linear_search(items, target, key=lambda item: item):
    """Kembalikan (indeks, perbandingan); indeks -1 berarti tidak ditemukan."""
    comparisons = 0
    for index, item in enumerate(items):
        comparisons += 1
        if key(item) == target:
            return index, comparisons
    return -1, comparisons
