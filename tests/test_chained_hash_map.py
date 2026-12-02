import unittest

from modules.chained_hash_map import ChainedHashMap


class ChainedHashMapTests(unittest.TestCase):
    def test_put_get_replace_remove(self):
        table = ChainedHashMap(initial_capacity=4)

        table.put("alpha", 1)
        table.put("beta", 2)
        self.assertEqual(2, table.size)
        self.assertEqual(1, table.get("alpha"))
        self.assertEqual(2, table.get("beta"))
        self.assertIsNone(table.get("missing"))

        replacement = object()
        table.put("alpha", replacement)
        self.assertIs(replacement, table.get("alpha"))
        self.assertEqual(2, table.size)

        self.assertEqual(2, table.remove("beta"))
        self.assertIsNone(table.get("beta"))
        self.assertEqual(1, table.size)
        self.assertIsNone(table.remove("beta"))

    def test_collision_is_resolved_by_chaining(self):
        table = ChainedHashMap(initial_capacity=1)
        first = "first"
        second = "second"
        table.put(first, "one")
        table.put(second, "two")
        self.assertEqual("one", table.get(first))
        self.assertEqual("two", table.get(second))

    def test_contains(self):
        table = ChainedHashMap()
        table.put("present", "value")
        self.assertTrue(table.contains("present"))
        self.assertFalse(table.contains("missing"))

    def test_rehash_preserves_values(self):
        table = ChainedHashMap(initial_capacity=2)
        initial_bucket_count = table.bucket_count
        value = object()
        for index in range(4):
            table.put("key-{0}".format(index), value)
        self.assertGreater(table.bucket_count, initial_bucket_count)
        self.assertEqual(4, table.size)
        self.assertIs(value, table.get("key-1"))
        self.assertIn("key-1", table.keys())

    def test_remove_preserves_other_bucket_entries(self):
        table = ChainedHashMap(initial_capacity=4)
        table.put("a", 1)
        table.put("b", 2)
        table.put("c", 3)
        table.remove("b")
        self.assertEqual(1, table.get("a"))
        self.assertEqual(3, table.get("c"))
        self.assertEqual(2, table.size)

    def test_clear_allows_reuse(self):
        table = ChainedHashMap(initial_capacity=1)
        table.put("a", 1)
        table.put("b", 2)
        table.clear()

        self.assertEqual(0, table.size)
        self.assertEqual([], table.keys())
        table.put("new", 3)
        self.assertEqual(3, table.get("new"))


if __name__ == "__main__":
    unittest.main()
