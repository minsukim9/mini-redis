"""A small binary tree with common traversal methods."""


class TreeNode:
    """A node in a binary tree."""

    __slots__ = ("value", "left", "right")

    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


class BinaryTree:
    """A general binary tree."""

    __slots__ = ("root",)

    def __init__(self, root=None):
        self.root = root

    def preorder(self):
        """Return values in root-left-right order."""
        result = []
        self._visit_preorder(self.root, result)
        return result

    def inorder(self):
        """Return values in left-root-right order."""
        result = []
        self._visit_inorder(self.root, result)
        return result

    def postorder(self):
        """Return values in left-right-root order."""
        result = []
        self._visit_postorder(self.root, result)
        return result

    def level_order(self):
        """Return values level by level, left to right."""
        if self.root is None:
            return []
        result = []
        current_level = [self.root]
        while current_level:
            next_level = []
            for node in current_level:
                result.append(node.value)
                if node.left is not None:
                    next_level.append(node.left)
                if node.right is not None:
                    next_level.append(node.right)
            current_level = next_level
        return result

    def _visit_preorder(self, node, result):
        if node is None:
            return
        result.append(node.value)
        self._visit_preorder(node.left, result)
        self._visit_preorder(node.right, result)

    def _visit_inorder(self, node, result):
        if node is None:
            return
        self._visit_inorder(node.left, result)
        result.append(node.value)
        self._visit_inorder(node.right, result)

    def _visit_postorder(self, node, result):
        if node is None:
            return
        self._visit_postorder(node.left, result)
        self._visit_postorder(node.right, result)
        result.append(node.value)


__all__ = ["TreeNode", "BinaryTree"]
