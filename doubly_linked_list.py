"""A small doubly linked list used by the Mini Redis LRU tracker.

The list supports constant-time insertion and removal at both ends as well
as constant-time removal of an arbitrary node.  Nodes are reused by
``move_to_front`` so callers can keep a stable reference to the node.
"""


class LinkedListNode:
    """Node of a doubly linked list."""

    __slots__ = ("prev", "next", "data")

    def __init__(self, data):
        self.prev = None
        self.next = None
        self.data = data


class DoublyLinkedList:
    """Doubly linked list with head and tail pointers."""

    __slots__ = ("head", "tail", "_size")

    def __init__(self):
        self.head = None
        self.tail = None
        self._size = 0

    @property
    def size(self):
        """Number of nodes currently stored in the list."""
        return self._size

    def insert_front(self, data):
        """Insert ``data`` at the front and return the new node."""
        node = LinkedListNode(data)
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
        """Insert ``data`` at the back or tail and return the new node."""
        node = LinkedListNode(data)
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
        """Remove and return the data at the front, or ``None`` if empty."""
        if self.head is None:
            return None
        return self.remove_node(self.head)

    def remove_back(self):
        """Remove and return the data at the back, or ``None`` if empty."""
        if self.tail is None:
            return None
        return self.remove_node(self.tail)

    def remove_node(self, node):
        """Detach ``node`` from the list and return its data."""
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
        self._size -= 1
        return node.data

    def move_to_front(self, node):
        """Move an existing node to the front without replacing it."""
        if node is self.head:
            return
        if node.prev is None or node.next is None:
            # A node can legitimately be the tail; handle it explicitly.
            if node.prev is None and node is not self.head:
                raise ValueError("node is not part of this list")
            if node.next is None and node is not self.tail:
                raise ValueError("node is not part of this list")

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
        """Return the data at the front, or ``None`` when empty."""
        if self.head is None:
            return None
        return self.head.data

    def peek_back(self):
        """Return the data at the tail, or ``None`` when empty."""
        if self.tail is None:
            return None
        return self.tail.data


__all__ = ["LinkedListNode", "DoublyLinkedList"]
