"""Core Mini Redis engine: strings, TTL, LRU, and memory accounting."""

import math
import time

from chained_hash_map import ChainedHashMap
from doubly_linked_list import DoublyLinkedList
from min_heap import MinHeap


class MemoryLimitError(Exception):
    """Raised when a set would push a single entry past maxmemory."""


class CacheEntry:
    """A stored string value together with its tracking metadata."""

    __slots__ = (
        "key",
        "value",
        "expire_at",
        "expire_serial",
        "lru_node",
    )

    def __init__(self, key, value, expire_at=None, expire_serial=None):
        self.key = key
        self.value = value
        self.expire_at = expire_at
        self.expire_serial = expire_serial
        self.lru_node = None


class MiniRedis:
    """A tiny string-keyed store with TTL and LRU eviction."""

    def __init__(self):
        self._map = ChainedHashMap()
        self._lru = DoublyLinkedList()
        self._ttl_heap = MinHeap()
        self.used_memory = 0
        self.maxmemory = 0
        self.evicted_keys = 0
        self._expire_serial = 0

    @staticmethod
    def _entry_bytes(key, value):
        return len(key.encode("utf-8")) + len(value.encode("utf-8"))

    def _delete_entry(self, entry):
        """Remove an entry from the hashmap and LRU list."""
        if entry is None:
            return
        if entry.lru_node is not None:
            self._lru.remove_node(entry.lru_node)
            entry.lru_node = None
        self._map.remove(entry.key)
        self.used_memory -= self._entry_bytes(entry.key, entry.value)

    def _purge_expired(self):
        """Remove due entries and discard stale TTL heap events."""
        now = time.time()
        while self._ttl_heap.size > 0:
            expire_at, serial, key = self._ttl_heap.peek()
            entry = self._map.get(key)

            if (
                entry is None
                or entry.expire_serial != serial
                or entry.expire_at != expire_at
            ):
                self._ttl_heap.pop()
                continue

            if expire_at > now:
                break

            self._ttl_heap.pop()
            self._delete_entry(entry)

    def _get_live_entry(self, key):
        """Return a live entry, purging an expired one when necessary."""
        self._purge_expired()
        entry = self._map.get(key)
        if entry is None:
            return None
        if entry.expire_at is not None and time.time() >= entry.expire_at:
            self._delete_entry(entry)
            return None
        return entry

    def _evict_lru(self):
        """Remove the oldest entry to satisfy maxmemory."""
        victim = self._lru.remove_back()
        self._map.remove(victim.key)
        self.used_memory -= self._entry_bytes(victim.key, victim.value)
        victim.lru_node = None
        self.evicted_keys += 1

    def set_value(self, key, value):
        """Store ``value`` under ``key`` and apply memory limits.

        Raises ``MemoryLimitError`` without changing state when the new
        entry's key and value alone exceed ``maxmemory``.
        """
        existing = self._get_live_entry(key)
        new_size = self._entry_bytes(key, value)

        if self.maxmemory > 0 and new_size > self.maxmemory:
            raise MemoryLimitError

        if existing is not None:
            self._delete_entry(existing)

        entry = CacheEntry(key, value)
        entry.lru_node = self._lru.insert_front(entry)
        self._map.put(key, entry)
        self.used_memory += new_size

        while self.maxmemory > 0 and self.used_memory > self.maxmemory:
            self._evict_lru()

    def get_value(self, key):
        """Return the value for ``key``, or ``None`` when unavailable."""
        entry = self._get_live_entry(key)
        if entry is None:
            return None
        self._lru.move_to_front(entry.lru_node)
        return entry.value

    def key_exists(self, key):
        """Return whether a live entry exists for ``key``."""
        return self._get_live_entry(key) is not None

    def delete_key(self, key):
        """Delete ``key`` and return 1 on success, 0 otherwise."""
        entry = self._get_live_entry(key)
        if entry is None:
            return 0
        self._delete_entry(entry)
        return 1

    def database_size(self):
        """Return the number of live entries in the hash map."""
        self._purge_expired()
        return self._map.size

    def all_keys(self):
        """Return all live keys currently present in the hash map."""
        self._purge_expired()
        return self._map.keys()

    def set_max_memory(self, size):
        """Set the configured memory limit in bytes."""
        if size < 0:
            raise ValueError("maxmemory cannot be negative")
        self.maxmemory = size

    def memory_info(self):
        """Return used_memory, maxmemory, and evicted_keys."""
        self._purge_expired()
        return self.used_memory, self.maxmemory, self.evicted_keys

    def expire(self, key, seconds):
        """Set an absolute TTL for ``key``.

        A non-positive duration expires the key immediately. The return
        value is 1 when the key existed and 0 otherwise.
        """
        entry = self._get_live_entry(key)
        if entry is None:
            return 0
        if seconds <= 0:
            self._delete_entry(entry)
            return 1

        self._expire_serial += 1
        entry.expire_at = time.time() + seconds
        entry.expire_serial = self._expire_serial
        self._ttl_heap.push((entry.expire_at, entry.expire_serial, key))
        return 1

    def remaining_ttl(self, key):
        """Return seconds remaining, -1 for no TTL, or -2 for absence."""
        entry = self._get_live_entry(key)
        if entry is None:
            return -2
        if entry.expire_at is None:
            return -1
        remaining = entry.expire_at - time.time()
        if remaining <= 0:
            self._delete_entry(entry)
            return -2
        return max(1, int(math.ceil(remaining)))


__all__ = ["CacheEntry", "MiniRedis", "MemoryLimitError"]
