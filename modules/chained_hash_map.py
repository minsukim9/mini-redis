"""Mini Redis를 위한 체이닝 해시맵 구현입니다.

버킷은 연결 리스트 배열이며 충돌이 발생하면 해당 체인을 순회합니다.
자료구조의 동작 원리를 드러내기 위해 Python 내장 hash와 dict를 사용하지 않습니다.
"""

from .doubly_linked_list import DoublyLinkedList


class ChainedHashMap:
    """버킷별 연결 리스트로 충돌을 처리하는 해시맵입니다."""

    def __init__(self, initial_capacity=8):
        if initial_capacity < 1:
            raise ValueError("initial_capacity must be at least 1")
        self._buckets = [DoublyLinkedList() for _ in range(initial_capacity)]
        self._size = 0

    @property
    def bucket_count(self):
        """현재 할당된 버킷 수를 반환합니다."""
        return len(self._buckets)

    @property
    def size(self):
        """저장된 키-값 쌍의 수를 반환합니다."""
        return self._size

    def _bucket_index(self, key):
        """문자열 키가 들어갈 버킷 인덱스를 계산합니다."""
        return self._hash_for_size(key, len(self._buckets))

    @staticmethod
    def _hash_for_size(key, size):
        digest = 2166136261
        for byte in key.encode("utf-8"):
            digest = (digest ^ byte) * 1099511628211 & 0xFFFFFFFFFFFFFFFF
        return digest % size

    def put(self, key, value):
        """``key``에 대응하는 값을 삽입하거나 교체합니다."""
        bucket = self._buckets[self._bucket_index(key)]
        node = bucket.head

        while node is not None:
            node_key, _ = node.data
            if node_key == key:
                node.data = (key, value)
                return
            node = node.next

        bucket.insert_back((key, value))
        self._size += 1
        if self._size / len(self._buckets) > 0.75:
            self._resize(len(self._buckets) * 2)

    def get(self, key):
        """``key``의 값을 반환하며, 없으면 ``None``을 반환합니다."""
        bucket = self._buckets[self._bucket_index(key)]
        node = bucket.head
        while node is not None:
            node_key, value = node.data
            if node_key == key:
                return value
            node = node.next
        return None

    def remove(self, key):
        """``key``를 삭제해 값을 반환하며, 없으면 ``None``을 반환합니다."""
        bucket = self._buckets[self._bucket_index(key)]
        node = bucket.head

        while node is not None:
            node_key, value = node.data
            if node_key == key:
                bucket.remove_node(node)
                self._size -= 1
                return value
            node = node.next
        return None

    def contains(self, key):
        """해시맵에 ``key``가 있는지 반환합니다."""
        bucket = self._buckets[self._bucket_index(key)]
        node = bucket.head
        while node is not None:
            node_key, _ = node.data
            if node_key == key:
                return True
            node = node.next
        return False

    def keys(self):
        """모든 키를 순서 보장 없이 반환합니다."""
        result = []
        for bucket in self._buckets:
            node = bucket.head
            while node is not None:
                key, _ = node.data
                result.append(key)
                node = node.next
        return result

    def clear(self):
        """해시맵의 모든 키를 삭제합니다."""
        for bucket in self._buckets:
            bucket.clear()
        self._size = 0

    def _resize(self, new_capacity):
        new_buckets = [DoublyLinkedList() for _ in range(new_capacity)]
        for bucket in self._buckets:
            node = bucket.head
            while node is not None:
                key, value = node.data
                new_index = self._hash_for_size(key, new_capacity)
                new_buckets[new_index].insert_back((key, value))
                node = node.next
        self._buckets = new_buckets


__all__ = ["ChainedHashMap"]
