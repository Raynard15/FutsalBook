"""Queue FIFO berbasis linked list dengan enqueue/dequeue O(1)."""


class _Node:
    def __init__(self, value):
        self.value = value
        self.next = None


class Queue:
    """Antrian FIFO sederhana untuk booking yang menunggu."""

    def __init__(self):
        self._front = None
        self._rear = None
        self._size = 0

    def enqueue(self, value):
        """Menambahkan data ke belakang antrian. Kompleksitas: O(1)."""
        node = _Node(value)
        if self._rear is None:
            self._front = self._rear = node
        else:
            self._rear.next = node
            self._rear = node
        self._size += 1

    def dequeue(self):
        """Mengambil data terdepan; melempar IndexError jika kosong. O(1)."""
        if self._front is None:
            raise IndexError("dequeue dari antrian kosong")
        value = self._front.value
        self._front = self._front.next
        if self._front is None:
            self._rear = None
        self._size -= 1
        return value

    def peek(self):
        """Melihat data terdepan tanpa menghapusnya."""
        if self._front is None:
            return None
        return self._front.value

    def to_list(self):
        """Mengembalikan snapshot isi antrian dari depan ke belakang."""
        values = []
        current = self._front
        while current is not None:
            values.append(current.value)
            current = current.next
        return values

    def is_empty(self):
        return self._size == 0

    def __len__(self):
        return self._size
