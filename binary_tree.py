"""일반적인 순회 기능을 제공하는 이진 트리입니다."""


class TreeNode:
    """이진 트리의 노드입니다."""

    __slots__ = ("value", "left", "right")

    def __init__(self, value, left=None, right=None):
        self.value = value
        self.left = left
        self.right = right


class BinaryTree:
    """일반 이진 트리입니다."""

    __slots__ = ("root",)

    def __init__(self, root=None):
        self.root = root

    def preorder(self):
        """루트-왼쪽-오른쪽 순서의 값을 반환합니다."""
        result = []
        self._visit_preorder(self.root, result)
        return result

    def inorder(self):
        """왼쪽-루트-오른쪽 순서의 값을 반환합니다."""
        result = []
        self._visit_inorder(self.root, result)
        return result

    def postorder(self):
        """왼쪽-오른쪽-루트 순서의 값을 반환합니다."""
        result = []
        self._visit_postorder(self.root, result)
        return result

    def level_order(self):
        """각 레벨을 왼쪽부터 순회한 값을 반환합니다."""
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
