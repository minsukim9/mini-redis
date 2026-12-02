"""스택, 큐, 덱의 기본 동작을 구현합니다."""

from .dynamic_array import DynamicArray


class Stack:
    """동적 배열로 구현한 후입선출 컨테이너입니다."""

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
    """동적 배열과 읽기 위치를 사용하는 선입선출 컨테이너입니다."""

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
        if self._head == len(self._items):
            self._items.clear()
            self._head = 0
        return value

    def peek(self):
        if self._head >= len(self._items):
            raise IndexError("peek from an empty queue")
        return self._items.get(self._head)

    def __len__(self):
        return len(self._items) - self._head


class Deque:
    """Python 리스트로 구현한 양방향 큐입니다."""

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
