import unittest

from modules.min_heap import MinHeap


class MinHeapTests(unittest.TestCase):
    def test_nested_few_values(self):
        heap = MinHeap([5, 2, 8, 1, 9, 3])
        self.assertEqual(1, heap.peek())
        self.assertEqual(1, heap.pop())
        self.assertEqual(2, heap.pop())
        self.assertEqual(3, heap.pop())
        self.assertEqual(5, heap.pop())
        self.assertEqual(8, heap.pop())
        self.assertEqual(9, heap.pop())
        self.assertEqual(0, heap.size)

    def test_peek_does_not_remove(self):
        heap = MinHeap()
        heap.push(7)
        heap.push(3)
        self.assertEqual(3, heap.peek())
        self.assertEqual(2, heap.size)
        self.assertEqual(3, heap.pop())
        self.assertEqual(7, heap.pop())

    def test_push_rebuilds_heap(self):
        heap = MinHeap()
        for value in [5, 1, 4, 2, 3]:
            heap.push(value)
        extracted = []
        while heap.size:
            extracted.append(heap.pop())
        self.assertEqual([1, 2, 3, 4, 5], extracted)

    def test_empty_operations(self):
        heap = MinHeap()
        self.assertEqual(0, heap.size)
        with self.assertRaises(IndexError):
            heap.pop()
        with self.assertRaises(IndexError):
            heap.peek()


if __name__ == "__main__":
    unittest.main()
