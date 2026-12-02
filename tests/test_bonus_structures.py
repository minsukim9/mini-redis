import unittest

from modules.binary_tree import BinaryTree, TreeNode
from modules.bst import BinarySearchTree
from modules.dynamic_array import DynamicArray
from modules.pubsub import PubSubManager
from modules.stack_queue_deque import Deque, Queue, Stack


class DynamicArrayTests(unittest.TestCase):
    def test_append_get_set_remove(self):
        array = DynamicArray(2)
        array.append("a")
        array.append("b")
        self.assertEqual(2, len(array))
        self.assertEqual(2, array.capacity)
        array.append("c")
        self.assertEqual(4, array.capacity)
        self.assertEqual(3, len(array))
        self.assertEqual("c", array.get(2))

        self.assertEqual("a", array.set(0, "z"))
        self.assertEqual("z", array.get(0))
        self.assertEqual("b", array.remove(1))
        self.assertEqual(["z", "c"], [array.get(0), array.get(1)])
        self.assertEqual("c", array.pop())
        self.assertEqual(1, len(array))
        self.assertEqual("z", array.get(0))

    def test_index_errors(self):
        array = DynamicArray()
        with self.assertRaises(IndexError):
            array.get(0)
        with self.assertRaises(IndexError):
            array.remove(0)


class ControlFlowTests(unittest.TestCase):
    def test_stack_lifo(self):
        stack = Stack()
        stack.push("a")
        stack.push("b")
        self.assertEqual("b", stack.pop())
        self.assertEqual("a", stack.pop())

    def test_queue_fifo(self):
        queue = Queue()
        queue.enqueue("a")
        queue.enqueue("b")
        self.assertEqual("a", queue.dequeue())
        self.assertEqual("b", queue.dequeue())
        queue.enqueue("c")
        self.assertEqual("c", queue.peek())
        self.assertEqual("c", queue.dequeue())
        self.assertEqual(0, len(queue))

    def test_deque_both_ends(self):
        deque = Deque()
        deque.append("a")
        deque.appendleft("b")
        self.assertEqual("b", deque.popleft())
        self.assertEqual("a", deque.pop())


class TraversalAndSearchTreeTests(unittest.TestCase):
    def test_binary_tree_traversals(self):
        root = TreeNode("a")
        root.left = TreeNode("b", TreeNode("d"), TreeNode("e"))
        root.right = TreeNode("c")
        tree = BinaryTree(root)

        self.assertEqual(["a", "b", "d", "e", "c"], tree.preorder())
        self.assertEqual(["d", "b", "e", "a", "c"], tree.inorder())
        self.assertEqual(["d", "e", "b", "c", "a"], tree.postorder())
        self.assertEqual(["a", "b", "c", "d", "e"], tree.level_order())

    def test_bst_insert_search_delete_and_order(self):
        tree = BinarySearchTree()
        for value in [10, 5, 15, 3, 7, 12, 20]:
            self.assertTrue(tree.insert(value))

        self.assertTrue(tree.contains(7))
        self.assertFalse(tree.contains(8))
        self.assertFalse(tree.insert(7))

        self.assertEqual([3, 5, 7, 10, 12, 15, 20], tree.inorder())
        self.assertTrue(tree.delete(7))
        self.assertEqual([3, 5, 10, 12, 15, 20], tree.inorder())
        self.assertFalse(tree.delete(7))

        self.assertTrue(tree.delete(15))
        self.assertEqual([3, 5, 10, 12, 20], tree.inorder())
        self.assertTrue(tree.delete(10))
        self.assertEqual([3, 5, 12, 20], tree.inorder())


class PubSubTests(unittest.TestCase):
    def test_publish_routes_to_matching_subscriptions(self):
        manager = PubSubManager()
        news = manager.subscribe("news")
        second_news = manager.subscribe("news")
        stock = manager.subscribe("stock")

        self.assertEqual(2, manager.publish("news", "hello"))
        self.assertEqual("hello", news.dequeue())
        self.assertEqual("hello", second_news.dequeue())
        self.assertIsNone(stock.dequeue())
        self.assertEqual(2, manager.subscriber_count("news"))

        manager.unsubscribe(second_news)
        self.assertEqual(1, manager.subscriber_count("news"))
        self.assertEqual(1, manager.publish("news", "again"))
        self.assertEqual("again", news.dequeue())

    def test_callback_subscription_does_not_buffer_messages(self):
        manager = PubSubManager()
        received = []
        subscription = manager.subscribe(
            "news",
            lambda channel, message: received.append((channel, message)),
        )

        self.assertEqual(1, manager.publish("news", "hello"))
        self.assertEqual([("news", "hello")], received)
        self.assertEqual(0, subscription.pending())


if __name__ == "__main__":
    unittest.main()
