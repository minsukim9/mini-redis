"""A small binary search tree implementation."""


class BSTNode:
    """A node in a binary search tree."""

    __slots__ = ("key", "left", "right")

    def __init__(self, key):
        self.key = key
        self.left = None
        self.right = None


class BinarySearchTree:
    """An unbalanced binary search tree."""

    __slots__ = ("root",)

    def __init__(self):
        self.root = None

    def insert(self, key):
        """Insert ``key`` if it is not already present.

        Returns True when the key was inserted and False otherwise.
        Duplicate keys are ignored.
        """
        if self.root is None:
            self.root = BSTNode(key)
            return True

        current = self.root
        while True:
            if key == current.key:
                return False
            if key < current.key:
                if current.left is None:
                    current.left = BSTNode(key)
                    return True
                current = current.left
            else:
                if current.right is None:
                    current.right = BSTNode(key)
                    return True
                current = current.right

    def contains(self, key):
        """Return whether ``key`` is present."""
        return self._search(self.root, key)

    def delete(self, key):
        """Delete ``key`` if it exists.

        Returns True when the key was found and removed, and False when
        the key was absent.
        """
        if self.root is None:
            return False
        new_root, deleted = self._delete_node(self.root, key)
        self.root = new_root
        return deleted

    def inorder(self):
        """Return values in ascending order."""
        result = []
        self._inorder(self.root, result)
        return result

    def clear(self):
        self.root = None

    def _search(self, node, key):
        if node is None:
            return False
        if key == node.key:
            return True
        if key < node.key:
            return self._search(node.left, key)
        return self._search(node.right, key)

    def _delete_node(self, node, key):
        """Delete ``key`` from the subtree rooted at ``node``.

        Returns a ``(new_subtree_root, deleted)`` pair. The boolean tracks
        whether the key was actually present.
        """
        if node is None:
            return None, False
        if key < node.key:
            node.left, deleted = self._delete_node(node.left, key)
            return node, deleted
        if key > node.key:
            node.right, deleted = self._delete_node(node.right, key)
            return node, deleted

        if node.left is None:
            return node.right, True
        if node.right is None:
            return node.left, True

        successor = self._leftmost(node.right)
        node.key = successor.key
        node.right, _ = self._delete_node(node.right, successor.key)
        return node, True

    def _leftmost(self, node):
        while node.left is not None:
            node = node.left
        return node

    def _inorder(self, node, result):
        if node is None:
            return
        self._inorder(node.left, result)
        result.append(node.key)
        self._inorder(node.right, result)


__all__ = ["BSTNode", "BinarySearchTree"]
