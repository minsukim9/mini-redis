"""기본 이진 탐색 트리 구현입니다."""


class BSTNode:
    """이진 탐색 트리의 노드입니다."""

    __slots__ = ("key", "left", "right")

    def __init__(self, key):
        self.key = key
        self.left = None
        self.right = None


class BinarySearchTree:
    """균형 조정을 하지 않는 이진 탐색 트리입니다."""

    __slots__ = ("root",)

    def __init__(self):
        self.root = None

    def insert(self, key):
        """중복되지 않은 ``key``를 삽입합니다.

        삽입하면 True, 이미 존재하면 False를 반환합니다.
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
        """``key``가 트리에 있는지 반환합니다."""
        return self._search(self.root, key)

    def delete(self, key):
        """존재하는 ``key``를 삭제합니다.

        삭제하면 True, 키가 없으면 False를 반환합니다.
        """
        if self.root is None:
            return False
        new_root, deleted = self._delete_node(self.root, key)
        self.root = new_root
        return deleted

    def inorder(self):
        """값을 오름차순으로 반환합니다."""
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
        """``node``를 루트로 하는 하위 트리에서 ``key``를 삭제합니다.

        ``(새 하위 트리 루트, 삭제 여부)`` 쌍을 반환합니다.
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
