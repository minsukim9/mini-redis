"""문자열 저장, TTL, LRU, 메모리 계산을 담당하는 Mini Redis 엔진입니다."""

import math
import time

from .chained_hash_map import ChainedHashMap
from .doubly_linked_list import DoublyLinkedList
from .min_heap import MinHeap


class MemoryLimitError(Exception):
    """단일 항목이 maxmemory를 초과할 때 발생하는 예외입니다."""


class CacheEntry:
    """문자열 값과 추적용 메타데이터를 함께 보관합니다."""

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
    """TTL과 LRU 제거 정책을 제공하는 문자열 키 저장소입니다."""

    def __init__(self, clock=None):
        self._map = ChainedHashMap()
        self._lru = DoublyLinkedList()
        self._ttl_heap = MinHeap()
        self._clock = time.time if clock is None else clock
        self._used_memory = 0
        self._maxmemory = 0
        self._evicted_keys = 0
        self._expire_serial = 0

    @property
    def used_memory(self):
        """현재 키와 값이 사용하는 UTF-8 바이트 수를 반환합니다."""
        return self._used_memory

    @property
    def maxmemory(self):
        """설정된 최대 메모리 바이트 수를 반환합니다."""
        return self._maxmemory

    @property
    def evicted_keys(self):
        """LRU 정책으로 제거된 누적 키 수를 반환합니다."""
        return self._evicted_keys

    @staticmethod
    def _entry_bytes(key, value):
        return len(key.encode("utf-8")) + len(value.encode("utf-8"))

    def _remove_entry(self, entry, evicted=False):
        """항목을 모든 인덱스에서 제거하고 메모리 계산을 갱신합니다."""
        if entry is None:
            return False
        if self._map.get(entry.key) is not entry:
            return False
        if entry.lru_node is not None:
            self._lru.remove_node(entry.lru_node)
            entry.lru_node = None
        self._map.remove(entry.key)
        self._used_memory -= self._entry_bytes(entry.key, entry.value)
        if evicted:
            self._evicted_keys += 1
        return True

    def _purge_expired(self, now):
        """만료된 항목을 제거하고 오래된 TTL 이벤트를 버립니다."""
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
            self._remove_entry(entry)

    def _get_live_entry(self, key, now):
        """필요하면 만료 항목을 정리하고 유효한 항목을 반환합니다."""
        self._purge_expired(now)
        entry = self._map.get(key)
        if entry is None:
            return None
        if entry.expire_at is not None and now >= entry.expire_at:
            self._remove_entry(entry)
            return None
        return entry

    def _evict_lru(self):
        """maxmemory를 맞추기 위해 가장 오래된 항목을 제거합니다."""
        victim = self._lru.peek_back()
        if victim is None or not self._remove_entry(victim, evicted=True):
            raise RuntimeError("LRU index is inconsistent")

    def set_value(self, key, value):
        """``key``에 ``value``를 저장하고 메모리 제한을 적용합니다.

        새 항목 하나만으로 ``maxmemory``를 초과하면 상태를 바꾸지 않고
        ``MemoryLimitError``를 발생시킵니다.
        """
        existing = self._get_live_entry(key, self._clock())
        new_size = self._entry_bytes(key, value)

        if self._maxmemory > 0 and new_size > self._maxmemory:
            raise MemoryLimitError

        if existing is not None:
            self._remove_entry(existing)

        entry = CacheEntry(key, value)
        entry.lru_node = self._lru.insert_front(entry)
        self._map.put(key, entry)
        self._used_memory += new_size

        while self._maxmemory > 0 and self._used_memory > self._maxmemory:
            self._evict_lru()

    def get_value(self, key):
        """``key``의 값을 반환하며, 없으면 ``None``을 반환합니다."""
        entry = self._get_live_entry(key, self._clock())
        if entry is None:
            return None
        self._lru.move_to_front(entry.lru_node)
        return entry.value

    def key_exists(self, key):
        """``key``에 유효한 항목이 있는지 반환합니다."""
        return self._get_live_entry(key, self._clock()) is not None

    def delete_key(self, key):
        """``key``를 삭제하고 성공하면 1, 없으면 0을 반환합니다."""
        entry = self._get_live_entry(key, self._clock())
        if entry is None:
            return 0
        self._remove_entry(entry)
        return 1

    def database_size(self):
        """해시맵에 있는 유효한 항목 수를 반환합니다."""
        self._purge_expired(self._clock())
        return self._map.size

    def all_keys(self):
        """현재 저장된 모든 유효한 키를 반환합니다."""
        self._purge_expired(self._clock())
        return self._map.keys()

    def set_max_memory(self, size):
        """최대 메모리를 바이트 단위로 설정합니다."""
        if size < 0:
            raise ValueError("maxmemory cannot be negative")
        self._maxmemory = size

    def memory_info(self):
        """사용량, 최대 메모리, 제거된 키 수를 반환합니다."""
        self._purge_expired(self._clock())
        return self._used_memory, self._maxmemory, self._evicted_keys

    def expire(self, key, seconds):
        """``key``에 절대 만료 시각 기반 TTL을 설정합니다.

        0 이하의 시간은 키를 즉시 만료시킵니다. 키가 있으면 1,
        없으면 0을 반환합니다.
        """
        now = self._clock()
        entry = self._get_live_entry(key, now)
        if entry is None:
            return 0
        if seconds <= 0:
            self._remove_entry(entry)
            return 1

        self._expire_serial += 1
        entry.expire_at = now + seconds
        entry.expire_serial = self._expire_serial
        self._ttl_heap.push((entry.expire_at, entry.expire_serial, key))
        return 1

    def remaining_ttl(self, key):
        """남은 초를 반환하며, TTL이 없으면 -1, 키가 없으면 -2입니다."""
        now = self._clock()
        entry = self._get_live_entry(key, now)
        if entry is None:
            return -2
        if entry.expire_at is None:
            return -1
        remaining = entry.expire_at - now
        if remaining <= 0:
            self._remove_entry(entry)
            return -2
        return max(1, int(math.ceil(remaining)))


__all__ = ["MiniRedis", "MemoryLimitError"]
