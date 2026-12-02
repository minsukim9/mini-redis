"""Simple demonstrations of stacks, queues, and double-ended queues."""

from dynamic_array import DynamicArray


class Stack:
    """LIFO container implemented with a dynamic array."""

    def __init__(self):
        self._items = DynamicArray()

    def push(self, value):
        self._items.append(value)

    def pop(self):
        if not self._items:
            raise IndexError("pop from an empty stack")
        return self._items.pop()

    def peek(self):
        if not self._items:
            raise IndexError("peek from an empty stack")
        return self._items.get(len(self._items) - 1)

    def __len__(self):
        return len(self._items)


class Queue:
    """FIFO container using a dynamic array and a read cursor."""

    def __init__(self):
        self._items = DynamicArray()
        self._head = 0

    def enqueue(self, value):
        self._items.append(value)

    def dequeue(self):
        if self._head >= len(self._items):
            raise IndexError("dequeue from an empty queue")
        value = self._items.get(self._head)
        self._head += 1
        return value

    def peek(self):
        if self._head >= len(self._items):
            raise IndexError("peek from an empty queue")
        return self._items.get(self._head)

    def __len__(self):
        return len(self._items) - self._head


class Deque:
    """Double-ended queue implemented with a plain Python list."""

    def __init__(self):
        self._items = []

    def append(self, value):
        self._items.append(value)

    def appendleft(self, value):
        self._items.insert(0, value)

    def pop(self):
        if not self._items:
            raise IndexError("pop from an empty deque")
        return self._items.pop()

    def popleft(self):
        if not self._items:
            raise IndexError("pop from an empty deque")
        return self._items.pop(0)

    def __len__(self):
        return len(self._items)
