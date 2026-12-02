"""Chained hash map implementation for Mini Redis.

Buckets are fixed-size arrays of linked-list heads; collisions are resolved
by walking the bucket's chain.  The implementation deliberately avoids
Python's built-in hash/dict so it demonstrates the underlying mechanics.
"""

from doubly_linked_list import DoublyLinkedList


class ChainedHashMap:
    """A hash map that resolves collisions with per-bucket linked lists."""

    def __init__(self, initial_capacity=8):
        if initial_capacity < 1:
            raise ValueError("initial_capacity must be at least 1")
        self._buckets = [DoublyLinkedList() for _ in range(initial_capacity)]
        self._size = 0

    @property
    def bucket_count(self):
        """Return the number of buckets currently allocated."""
        return len(self._buckets)

    @property
    def size(self):
        """Return the number of key-value pairs stored."""
        return self._size

    def _bucket_index(self, key):
        """Compute the bucket index for a string key."""
        digest = 2166136261
        for byte in key.encode("utf-8"):
            digest = (digest ^ byte) * 1099511628211 & 0xFFFFFFFFFFFFFFFF
        return digest % len(self._buckets)

    def put(self, key, value):
        """Insert or replace the value associated with ``key``."""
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
        """Return the value for ``key`` or ``None`` when it is absent."""
        bucket = self._buckets[self._bucket_index(key)]
        node = bucket.head
        while node is not None:
            node_key, value = node.data
            if node_key == key:
                return value
            node = node.next
        return None

    def remove(self, key):
        """Remove ``key`` and return its stored value, or ``None``."""
        bucket = self._buckets[self._bucket_index(key)]
        node = bucket.head
        previous = None

        while node is not None:
            node_key, value = node.data
            if node_key == key:
                if previous is None:
                    bucket.head = node.next
                    if node.next is not None:
                        node.next.prev = None
                    else:
                        bucket.tail = None
                else:
                    previous.next = node.next
                    if node.next is not None:
                        node.next.prev = previous
                    else:
                        bucket.tail = previous

                bucket._size -= 1
                self._size -= 1
                node.prev = None
                node.next = None
                return value
            previous = node
            node = node.next
        return None

    def contains(self, key):
        """Return whether ``key`` is present in the map."""
        bucket = self._buckets[self._bucket_index(key)]
        node = bucket.head
        while node is not None:
            node_key, _ = node.data
            if node_key == key:
                return True
            node = node.next
        return False

    def keys(self):
        """Return all keys in an unspecified order."""
        result = []
        for bucket in self._buckets:
            node = bucket.head
            while node is not None:
                key, _ = node.data
                result.append(key)
                node = node.next
        return result

    def clear(self):
        """Remove every key from the map."""
        for bucket in self._buckets:
            bucket.head = None
            bucket.tail = None
            bucket._size = 0
        self._size = 0

    def _resize(self, new_capacity):
        new_buckets = [DoublyLinkedList() for _ in range(new_capacity)]
        for bucket in self._buckets:
            node = bucket.head
            while node is not None:
                key, value = node.data
                new_index = self._hash_key_for_size(key, new_capacity)
                new_buckets[new_index].insert_back((key, value))
                node = node.next
        self._buckets = new_buckets

    def _hash_key_for_size(self, key, size):
        digest = 2166136261
        for byte in key.encode("utf-8"):
            digest = (digest ^ byte) * 1099511628211 & 0xFFFFFFFFFFFFFFFF
        return digest % size


__all__ = ["ChainedHashMap"]
