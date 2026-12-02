import unittest

from modules.doubly_linked_list import DoublyLinkedList


class DoublyLinkedListTests(unittest.TestCase):
    def test_insert_and_remove_from_ends(self):
        linked_list = DoublyLinkedList()
        first = linked_list.insert_front("first")
        second = linked_list.insert_back("second")

        self.assertEqual(2, linked_list.size)
        self.assertIs(first, linked_list.head)
        self.assertIs(second, linked_list.tail)
        self.assertEqual("second", linked_list.peek_back())

        linked_list.insert_front("third")
        self.assertEqual("third", linked_list.peek_front())

        self.assertEqual("third", linked_list.remove_front())
        self.assertEqual("second", linked_list.remove_back())
        self.assertEqual(1, linked_list.size)

    def test_remove_node_connects_both_sides(self):
        linked_list = DoublyLinkedList()
        nodes = [
            linked_list.insert_back("a"),
            linked_list.insert_back("b"),
            linked_list.insert_back("c"),
            linked_list.insert_back("d"),
        ]

        self.assertIs(nodes[1], nodes[2].prev)
        self.assertIs(nodes[2], nodes[1].next)

        result = linked_list.remove_node(nodes[1])
        self.assertEqual("b", result)
        self.assertIs(nodes[0], nodes[2].prev)
        self.assertIs(nodes[2], nodes[0].next)
        self.assertEqual(["a", "c", "d"], self._values(linked_list))

    def test_move_to_front_keeps_node_identity(self):
        linked_list = DoublyLinkedList()
        first = linked_list.insert_back("f")
        middle = linked_list.insert_back("m")
        tail = linked_list.insert_back("t")

        linked_list.move_to_front(tail)

        self.assertIs(tail, linked_list.head)
        self.assertIs(tail.next, first)
        self.assertIs(first.prev, tail)
        self.assertIs(middle, linked_list.tail)
        self.assertEqual(["t", "f", "m"], self._values(linked_list))

    def test_remove_from_each_end_of_single_node_list(self):
        linked_list = DoublyLinkedList()
        node = linked_list.insert_front("only")
        self.assertEqual("only", linked_list.remove_back())
        self.assertIsNone(linked_list.head)
        self.assertIsNone(linked_list.tail)
        self.assertIsNone(node.next)

    def test_peek_empty_list(self):
        linked_list = DoublyLinkedList()
        self.assertIsNone(linked_list.peek_front())
        self.assertIsNone(linked_list.peek_back())

    def test_empty_removals_return_none(self):
        linked_list = DoublyLinkedList()
        self.assertIsNone(linked_list.remove_front())
        self.assertIsNone(linked_list.remove_back())

    def test_foreign_and_removed_nodes_are_rejected(self):
        first = DoublyLinkedList()
        second = DoublyLinkedList()
        node = first.insert_back("value")

        with self.assertRaises(ValueError):
            second.remove_node(node)
        self.assertEqual(1, first.size)
        self.assertEqual(0, second.size)

        first.remove_node(node)
        with self.assertRaises(ValueError):
            first.remove_node(node)
        with self.assertRaises(ValueError):
            first.move_to_front(node)
        self.assertEqual(0, first.size)

    def test_clear_detaches_all_nodes(self):
        linked_list = DoublyLinkedList()
        first = linked_list.insert_back("a")
        second = linked_list.insert_back("b")
        linked_list.clear()

        self.assertEqual(0, linked_list.size)
        self.assertIsNone(linked_list.head)
        self.assertIsNone(linked_list.tail)
        with self.assertRaises(ValueError):
            linked_list.remove_node(first)
        with self.assertRaises(ValueError):
            linked_list.move_to_front(second)

    def _values(self, linked_list):
        values = []
        node = linked_list.head
        while node is not None:
            values.append(node.data)
            node = node.next
        return values


if __name__ == "__main__":
    unittest.main()
