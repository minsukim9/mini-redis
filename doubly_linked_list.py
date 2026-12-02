"""Mini Redis의 LRU 추적에 사용하는 이중 연결 리스트입니다.

양 끝 삽입과 삭제, 지정 노드 삭제를 O(1)에 수행합니다.
``move_to_front``는 기존 노드를 재사용하므로 외부의 노드 참조가 유지됩니다.
"""


class LinkedListNode:
    """이중 연결 리스트의 노드입니다."""

    __slots__ = ("prev", "next", "data", "_owner")

    def __init__(self, data):
        self.prev = None
        self.next = None
        self.data = data
        self._owner = None


class DoublyLinkedList:
    """머리와 꼬리 포인터를 관리하는 이중 연결 리스트입니다."""

    __slots__ = ("head", "tail", "_size")

    def __init__(self):
        self.head = None
        self.tail = None
        self._size = 0

    @property
    def size(self):
        """현재 리스트에 들어 있는 노드 수를 반환합니다."""
        return self._size

    def insert_front(self, data):
        """``data``를 맨 앞에 넣고 새 노드를 반환합니다."""
        node = LinkedListNode(data)
        node._owner = self
        if self.head is None:
            self.head = node
            self.tail = node
        else:
            node.next = self.head
            self.head.prev = node
            self.head = node
        self._size += 1
        return node

    def insert_back(self, data):
        """``data``를 맨 뒤에 넣고 새 노드를 반환합니다."""
        node = LinkedListNode(data)
        node._owner = self
        if self.tail is None:
            self.head = node
            self.tail = node
        else:
            node.prev = self.tail
            self.tail.next = node
            self.tail = node
        self._size += 1
        return node

    def remove_front(self):
        """맨 앞 데이터를 삭제해 반환하며, 비어 있으면 ``None``을 반환합니다."""
        if self.head is None:
            return None
        return self.remove_node(self.head)

    def remove_back(self):
        """맨 뒤 데이터를 삭제해 반환하며, 비어 있으면 ``None``을 반환합니다."""
        if self.tail is None:
            return None
        return self.remove_node(self.tail)

    def remove_node(self, node):
        """소속 노드를 분리해 데이터를 반환합니다."""
        self._validate_owner(node)
        if node.prev is not None:
            node.prev.next = node.next
        else:
            self.head = node.next

        if node.next is not None:
            node.next.prev = node.prev
        else:
            self.tail = node.prev

        node.prev = None
        node.next = None
        node._owner = None
        self._size -= 1
        return node.data

    def move_to_front(self, node):
        """기존 노드를 교체하지 않고 맨 앞으로 이동합니다."""
        self._validate_owner(node)
        if node is self.head:
            return

        prev = node.prev
        nxt = node.next
        if prev is not None:
            prev.next = nxt
        else:
            self.head = nxt
        if nxt is not None:
            nxt.prev = prev
        else:
            self.tail = prev

        node.prev = None
        node.next = self.head
        if self.head is not None:
            self.head.prev = node
        else:
            self.tail = node
        self.head = node

    def peek_front(self):
        """맨 앞 데이터를 반환하며, 비어 있으면 ``None``을 반환합니다."""
        if self.head is None:
            return None
        return self.head.data

    def peek_back(self):
        """맨 뒤 데이터를 반환하며, 비어 있으면 ``None``을 반환합니다."""
        if self.tail is None:
            return None
        return self.tail.data

    def clear(self):
        """모든 노드를 분리해 리스트를 비웁니다."""
        node = self.head
        while node is not None:
            next_node = node.next
            node.prev = None
            node.next = None
            node._owner = None
            node = next_node
        self.head = None
        self.tail = None
        self._size = 0

    def _validate_owner(self, node):
        if not isinstance(node, LinkedListNode) or node._owner is not self:
            raise ValueError("node is not part of this list")


__all__ = ["LinkedListNode", "DoublyLinkedList"]
