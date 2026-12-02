"""A minimal binary min-heap.

This module intentionally implements the heap operations directly instead of
using Python's ``heapq`` module.
"""


class MinHeap:
    """A min-heap backed by a dynamic array."""

    def __init__(self, values=None):
        self._items = []
        if values:
            for value in values:
                self.push(value)

    @property
    def size(self):
        """Return the number of elements in the heap."""
        return len(self._items)

    def push(self, value):
        """Push ``value`` onto the heap and restore the heap invariant."""
        self._items.append(value)
        self._heapify_up(len(self._items) - 1)

    def pop(self):
        """Remove and return the smallest element."""
        if not self._items:
            raise IndexError("pop from an empty min-heap")
        smallest = self._items[0]
        last = self._items.pop()
        if self._items:
            self._items[0] = last
            self._heapify_down(0)
        return smallest

    def peek(self):
        """Return the smallest element without removing it."""
        if not self._items:
            raise IndexError("peek from an empty min-heap")
        return self._items[0]

    def _heapify_up(self, index):
        """Move the element at ``index`` upward until heap order is restored."""
        while index > 0:
            parent = (index - 1) // 2
            if self._items[parent] <= self._items[index]:
                break
            self._items[parent], self._items[index] = (
                self._items[index],
                self._items[parent],
            )
            index = parent

    def _heapify_down(self, index):
        """Move the element at ``index`` downward until heap order is restored."""
        length = len(self._items)
        while True:
            left = index * 2 + 1
            right = left + 1
            smallest_child = None

            if left < length and self._items[left] < self._items[index]:
                smallest_child = left
            if right < length and (
                smallest_child is None or self._items[right] < self._items[smallest_child]
            ):
                smallest_child = right

            if smallest_child is None:
                break

            self._items[index], self._items[smallest_child] = (
                self._items[smallest_child],
                self._items[index],
            )
            index = smallest_child


__all__ = ["MinHeap"]
