"""기본 이진 최소 힙 구현입니다.

Python의 ``heapq``를 사용하지 않고 힙 연산을 직접 구현합니다.
"""


class MinHeap:
    """동적 배열을 기반으로 한 최소 힙입니다."""

    def __init__(self, values=None):
        self._items = []
        if values:
            for value in values:
                self.push(value)

    @property
    def size(self):
        """힙에 들어 있는 원소 수를 반환합니다."""
        return len(self._items)

    def push(self, value):
        """``value``를 추가하고 힙 불변식을 복원합니다."""
        self._items.append(value)
        self._heapify_up(len(self._items) - 1)

    def pop(self):
        """가장 작은 원소를 삭제해 반환합니다."""
        if not self._items:
            raise IndexError("pop from an empty min-heap")
        smallest = self._items[0]
        last = self._items.pop()
        if self._items:
            self._items[0] = last
            self._heapify_down(0)
        return smallest

    def peek(self):
        """가장 작은 원소를 삭제하지 않고 반환합니다."""
        if not self._items:
            raise IndexError("peek from an empty min-heap")
        return self._items[0]

    def _heapify_up(self, index):
        """``index``의 원소를 위로 이동해 힙 순서를 복원합니다."""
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
        """``index``의 원소를 아래로 이동해 힙 순서를 복원합니다."""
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
