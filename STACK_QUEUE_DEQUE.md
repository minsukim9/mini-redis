# Stack, Queue, and Deque

These three structures are among the most fundamental linear containers. They differ only in which end is allowed for insertion and removal.

## Stack (LIFO)

A stack follows the *last in, first out* rule. The newest element is removed first.

Operations:

- `push(value)` inserts at the top.
- `pop()` removes the top and returns its value.
- `peek()` returns the top without removing it.

An implementation can use a dynamic array: append at the logical top and remove from the logical top. Insertion and removal at the end are O(1) amortized. A linked list also works, but for this project the dynamic array implementation is simpler.

## Queue (FIFO)

A queue follows the *first in, first out* rule: the oldest element is removed first.

Operations:

- `enqueue(value)` adds to the back.
- `dequeue()` removes from the front and returns the value.
- `peek()` returns the front value without removing it.

One straightforward implementation keeps a dynamic array plus a read index. `enqueue` appends to the array; `dequeue` reads the element at the current index and advances the index. This is O(1) per operation, though the consumed prefix is not reclaimed unless a separate compaction step is added. A linked list with head and tail pointers is another common approach.

## Deque

A deque (double-ended queue) supports insertion and removal at both ends:

- `append(value)` and `appendleft(value)`
- `pop()` and `popleft()`
- `peek()` and `peekleft()` optionally

A Python list used for the implementation can support both ends with `append`/`pop` and `insert(0)`/`pop(0)`. The array-based approach is simple but shifting elements for the left end is O(n). A circular buffer or a doubly linked list is preferable when both-end operations need to be strictly O(1). This project uses the simple list-based version for demonstration.

## Relation to command history

A stack is useful for undo/redo style operations. A queue is useful for ordered delivery such as log pipelines or command history. A deque combines both behaviors and is useful for cached recent-item lists, sliding windows, and bidirectional traversal. These examples are intentionally kept separate from the hash-map/LRU core so the lower-level designs remain independent.

## Complexity summary

| Structure | Insert | Remove | Access |
| --- | --- | --- | --- |
| Stack | O(1) amortized | O(1) | O(1) |
| Queue (array + cursor) | O(1) amortized | O(1) | O(1) |
| Deque (list) | O(1) amortized at right, O(n) at left | O(1) at right, O(n) at left | O(1) |

For the application's command history example, a stack provides the most direct undo semantics; a deque becomes useful when both the most recent and the oldest commands must be inspected.
