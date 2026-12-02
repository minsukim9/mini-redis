"""기본 동적 배열 구현입니다."""


class DynamicArray:
    """용량이 부족하면 두 배로 확장하는 배열입니다."""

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
        """필요하면 내부 배열을 확장하고 값을 추가합니다."""
        if self._size == len(self._items):
            self._grow()
        self._items[self._size] = value
        self._size += 1

    def get(self, index):
        """``index`` 위치의 값을 반환합니다."""
        self._check_index(index)
        return self._items[index]

    def set(self, index, value):
        """``index`` 위치의 값을 바꾸고 이전 값을 반환합니다."""
        self._check_index(index)
        old_value = self._items[index]
        self._items[index] = value
        return old_value

    def remove(self, index):
        """``index`` 위치의 값을 삭제하고 뒤의 값을 앞으로 옮깁니다."""
        self._check_index(index)
        removed = self._items[index]
        for cursor in range(index, self._size - 1):
            self._items[cursor] = self._items[cursor + 1]
        self._items[self._size - 1] = None
        self._size -= 1
        return removed

    def pop(self):
        """마지막 값을 삭제해 반환합니다."""
        if self._size == 0:
            raise IndexError("pop from an empty dynamic array")
        self._size -= 1
        value = self._items[self._size]
        self._items[self._size] = None
        return value

    def clear(self):
        """할당된 공간은 유지하고 모든 값을 삭제합니다."""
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
