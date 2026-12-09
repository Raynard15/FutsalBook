"""Binary Search Tree (BST) untuk indeks berdasarkan kunci booking."""


class _Node:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.left = None
        self.right = None


class BinarySearchTree:
    """BST tanpa balancing; biaya operasi O(h), h adalah tinggi tree."""

    def __init__(self):
        self._root = None

    def insert(self, key, value):
        """Sisipkan atau perbarui nilai untuk key; mengembalikan perbandingan."""
        comparisons = 0
        if self._root is None:
            self._root = _Node(key, value)
            return comparisons

        current = self._root
        while True:
            comparisons += 1
            if key == current.key:
                current.value = value
                return comparisons
            if key < current.key:
                if current.left is None:
                    current.left = _Node(key, value)
                    return comparisons
                current = current.left
            else:
                if current.right is None:
                    current.right = _Node(key, value)
                    return comparisons
                current = current.right

    def search(self, key):
        """Cari key dan kembalikan (nilai, jumlah perbandingan)."""
        comparisons = 0
        current = self._root
        while current is not None:
            comparisons += 1
            if key == current.key:
                return current.value, comparisons
            current = current.left if key < current.key else current.right
        return None, comparisons
