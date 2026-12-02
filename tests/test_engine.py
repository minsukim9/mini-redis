import unittest

from modules.engine import MemoryLimitError, MiniRedis


class FakeClock:
    def __init__(self, now=1000.0):
        self.now = now

    def __call__(self):
        return self.now

    def advance(self, seconds):
        self.now += seconds


class MiniRedisCoreTests(unittest.TestCase):
    def test_set_get_overwrite_delete(self):
        store = MiniRedis()
        store.set_value("user:1", "Alice")
        self.assertEqual("Alice", store.get_value("user:1"))
        self.assertTrue(store.key_exists("user:1"))
        self.assertEqual(1, store.database_size())

        store.set_value("user:1", "Alicia")
        self.assertEqual("Alicia", store.get_value("user:1"))
        self.assertEqual(1, store.database_size())

        self.assertEqual(1, store.delete_key("user:1"))
        self.assertIsNone(store.get_value("user:1"))
        self.assertFalse(store.key_exists("user:1"))
        self.assertEqual(0, store.delete_key("user:1"))
        self.assertEqual(0, store.database_size())

    def test_empty_string_value_is_not_none(self):
        store = MiniRedis()
        store.set_value("key", "")
        self.assertEqual("", store.get_value("key"))
        self.assertTrue(store.key_exists("key"))

    def test_lru_eviction_count_and_bytes(self):
        store = MiniRedis()
        store.set_max_memory(10)
        store.set_value("a", "aa")  # 3바이트
        store.set_value("b", "bb")  # 3바이트
        store.set_value("c", "cc")  # 3바이트
        self.assertEqual(9, store.used_memory)

        store.set_value("d", "dd")  # 3바이트, 현재 합계 12바이트
        self.assertEqual(9, store.used_memory)
        self.assertIsNone(store.get_value("a"))
        self.assertEqual("bb", store.get_value("b"))
        self.assertEqual("cc", store.get_value("c"))
        self.assertEqual("dd", store.get_value("d"))
        self.assertEqual(1, store.evicted_keys)

    def test_get_promotes_entry_to_lru_head(self):
        store = MiniRedis()
        store.set_max_memory(5)
        store.set_value("a", "x")
        store.set_value("b", "y")
        self.assertEqual("x", store.get_value("a"))
        store.set_value("c", "z")
        self.assertEqual("x", store.get_value("a"))
        self.assertIsNone(store.get_value("b"))
        self.assertEqual("z", store.get_value("c"))

    def test_single_entry_larger_than_limit_is_rejected(self):
        store = MiniRedis()
        store.set_max_memory(4)
        store.set_value("a", "x")
        before = store.used_memory
        with self.assertRaises(MemoryLimitError):
            store.set_value("key", "value")
        self.assertEqual("x", store.get_value("a"))
        self.assertEqual(before, store.used_memory)
        self.assertEqual(0, store.evicted_keys)

    def test_unicode_memory_is_measured_in_utf8_bytes(self):
        store = MiniRedis()
        key = "한"
        value = "값"
        self.assertEqual(3, len(key.encode("utf-8")))
        self.assertEqual(3, len(value.encode("utf-8")))
        store.set_value(key, value)
        self.assertEqual(6, store.used_memory)

    def test_ttl_removal_and_no_lru_promotion(self):
        clock = FakeClock()
        store = MiniRedis(clock=clock)
        store.set_value("expire", "value")
        self.assertEqual(1, store.expire("expire", 5))
        self.assertEqual(5, store.remaining_ttl("expire"))
        clock.advance(5)
        self.assertIsNone(store.get_value("expire"))
        self.assertEqual(-2, store.remaining_ttl("expire"))
        self.assertEqual(0, store.key_exists("expire"))

    def test_set_replaces_ttl(self):
        store = MiniRedis()
        store.set_value("key", "old")
        store.expire("key", 60)
        store.set_value("key", "new")
        self.assertEqual(-1, store.remaining_ttl("key"))
        self.assertEqual("new", store.get_value("key"))

    def test_collection_queries_purge_expired_entries(self):
        clock = FakeClock()
        store = MiniRedis(clock=clock)
        store.set_value("expired", "value")
        store.set_value("live", "value")
        store.expire("expired", 2)
        clock.advance(2)

        self.assertEqual(1, store.database_size())
        self.assertEqual(["live"], store.all_keys())
        self.assertEqual((9, 0, 0), store.memory_info())

    def test_stale_ttl_event_does_not_remove_newer_expiry(self):
        clock = FakeClock()
        store = MiniRedis(clock=clock)
        store.set_value("key", "value")
        store.expire("key", 2)
        store.expire("key", 60)
        clock.advance(2)

        self.assertEqual(1, store.database_size())
        self.assertEqual("value", store.get_value("key"))
        self.assertGreater(store.remaining_ttl("key"), 0)

    def test_expire_missing_key(self):
        store = MiniRedis()
        self.assertEqual(0, store.expire("missing", 10))

    def test_expire_nonpositive_deletes_immediately(self):
        store = MiniRedis()
        store.set_value("key", "value")
        self.assertEqual(1, store.expire("key", 0))
        self.assertIsNone(store.get_value("key"))
        self.assertEqual(-2, store.remaining_ttl("key"))

    def test_maxmemory_below_single_entry(self):
        store = MiniRedis()
        store.set_max_memory(3)
        with self.assertRaises(MemoryLimitError):
            store.set_value("key", "value")

    def test_memory_metrics_are_read_only(self):
        store = MiniRedis()
        with self.assertRaises(AttributeError):
            store.used_memory = 1
        with self.assertRaises(AttributeError):
            store.maxmemory = 1
        with self.assertRaises(AttributeError):
            store.evicted_keys = 1

    def test_expiration_does_not_increment_eviction_count(self):
        clock = FakeClock()
        store = MiniRedis(clock=clock)
        store.set_value("key", "value")
        store.expire("key", 1)
        clock.advance(1)

        self.assertEqual(0, store.database_size())
        self.assertEqual(0, store.used_memory)
        self.assertEqual(0, store.evicted_keys)


if __name__ == "__main__":
    unittest.main()
