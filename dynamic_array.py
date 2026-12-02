"""A minimal dynamic array implementation."""


class DynamicArray:
    """An array that grows by doubling its capacity."""

    def __init__(self, initial_capacity=8):
        if initial_capacity < 1:
            raise ValueError("initial capacity must be positive")
        self._items = [None] * initial_capacity
        self._size = 0

    def __len__(self):
        return self._size

    @property
    def capacity(self):
        return len(self._items)

    def append(self, value):
        """Append one value, growing the backing array if needed."""
        if self._size == len(self._items):
            self._grow()
        self._items[self._size] = value
        self._size += 1

    def get(self, index):
        """Return the value at ``index``."""
        self._check_index(index)
        return self._items[index]

    def set(self, index, value):
        """Set the value at ``index`` and return the previous value."""
        self._check_index(index)
        old_value = self._items[index]
        self._items[index] = value
        return old_value

    def remove(self, index):
        """Remove the value at ``index`` and shift later values left."""
        self._check_index(index)
        removed = self._items[index]
        for cursor in range(index, self._size - 1):
            self._items[cursor] = self._items[cursor + 1]
        self._items[self._size - 1] = None
        self._size -= 1
        return removed

    def pop(self):
        """Remove and return the last value."""
        if self._size == 0:
            raise IndexError("pop from an empty dynamic array")
        self._size -= 1
        value = self._items[self._size]
        self._items[self._size] = None
        return value

    def clear(self):
        """Remove all values while retaining the allocated storage."""
        for index in range(self._size):
            self._items[index] = None
        self._size = 0

    def _check_index(self, index):
        if index < 0 or index >= self._size:
            raise IndexError("dynamic array index out of range")

    def _grow(self):
        old_capacity = len(self._items)
        new_capacity = old_capacity * 2
        new_items = [None] * new_capacity
        for index in range(self._size):
            new_items[index] = self._items[index]
        self._items = new_items


__all__ = ["DynamicArray"]
