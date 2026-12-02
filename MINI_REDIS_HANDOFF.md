# Mini Redis 구현 인수인계

핵심 기능과 보너스 과제 구현이 완료된 상태입니다. 아래 문서는 작업을 이어받을 때 필요한 설계 결정, 파일 구성, 검증 방법을 정리한 것입니다.

현재 구현은 최소 힙의 가장 빠른 이벤트부터 만료 항목을 정리하며, 오래된 TTL 이벤트는 `expire_serial`로 무시합니다. 전체 검증은 `python3 -m unittest discover -s tests -v`로 실행합니다.

## 1. 범위와 핵심 제약

- Python 3.8 이상에서 실행되는 단일 CLI 프로그램을 만든다.
- `SET`, `GET`, `DEL`, `EXISTS`, `DBSIZE`, `KEYS`, `CONFIG SET maxmemory`, `INFO memory`, `EXPIRE`, `TTL`을 제공한다.
- 해시맵, 이중 연결 리스트, 최소 힙은 모두 직접 구현한다.
- `dict`, `set`, `collections`는 사용하지 않는다. `OrderedDict`, `defaultdict`, `deque`도 사용하지 않는다.
- `heapq`를 내장 힙으로 사용하지 않는다.
- `list`는 버킷 배열이나 임시 목록 등 저수준 배열 용도로만 사용할 수 있다. 리스트 순차 탐색으로 키-값 조회를 대신해서는 안 된다.
- 네트워크, 파일 영속성, 멀티스레딩은 구현하지 않는다.

## 2. 권장 파일 구성

```text
.
├── mini_redis.py
├── engine.py
├── cli.py
├── doubly_linked_list.py
├── chained_hash_map.py
├── min_heap.py
├── dynamic_array.py
├── stack_queue_deque.py
├── binary_tree.py
├── bst.py
├── pubsub.py
├── STACK_QUEUE_DEQUE.md
└── tests/
    ├── test_doubly_linked_list.py
    ├── test_chained_hash_map.py
    ├── test_min_heap.py
    ├── test_engine.py
    ├── test_cli.py
    └── test_bonus_structures.py
```

`engine.py`는 명령 실행과 저장소 조정을 담당한다. `cli.py`는 프롬프트, 입력 파싱, 출력 형식만 담당한다. `doubly_linked_list.py`, `chained_hash_map.py`, `min_heap.py`는 서로 독립적으로 테스트 가능해야 하며, 상위 엔진 모듈에 의존하지 않는다.

## 3. 공통 데이터 모델

하나의 저장 항목을 `CacheEntry`로 나타낸다.

```python
class CacheEntry:
    __slots__ = (
        "key",            # str
        "value",          # str
        "expire_at",      # float or None
        "expire_serial",  # int, unique for this expiry
        "lru_node",       # node object in the LRU list
    )
```

- 해시맵의 값은 `CacheEntry`이다. key와 value 문자열을 따로 중첩 저장하지 않는다.
- 같은 `CacheEntry`는 LRU 리스트의 노드 데이터로도 참조된다.
- `expire_serial`은 TTL이 다시 설정될 때 증가시키는 토큰이다. TTL 힙의 오래된 이벤트가 새로 설정된 만료를 덮어쓰는 사고를 막기 위해 사용한다.
- `lru_node`는 이 항목의 LRU 위치를 즉시 찾기 위한 역참조다. 삭제와 최근 사용 갱신 모두 O(1)로 이 노드만으로 수행한다.

## 4. Doubly Linked List

`LinkedListNode`는 `prev`, `next`, `data` 세 필드를 가진다.

필수 메서드는 다음과 같다.

- `insert_front(data)`: 새 노드를 생성해 맨 앞에 추가하고 노드를 반환한다.
- `insert_back(data)`: 새 노드를 생성해 맨 뒤에 추가하고 노드를 반환한다.
- `remove_front()`: 맨 앞 노드를 분리하고 그 `data`를 반환한다.
- `remove_back()`: 맨 뒤 노드를 분리하고 반환한다.
- `remove_node(node)`: 지정된 노드를 리스트에서 분리하고 `data`를 반환한다.
- `move_to_front(node)`: 기존 `node`를 다른 곳으로 복사하지 않고, 같은 노드를 떼었다가 맨 앞에 다시 연결한다.
- `size`: 노드 개수.

`move_to_front`는 새 노드를 `insert_front`하는 방식으로 만들면 안 됩니다. 새 노드는 `CacheEntry`의 `lru_node`를 갱신하지 않는 한 기존 객체와 다른 노드가 되어 버리므로, 반드시 기존 객체의 `prev`/`next`만 재배선해야 합니다.

노드 제거 시, 양쪽 이웃의 해당 링크를 건너뛰어 연결하고, 제거된 노드의 `prev`/`next`를 비웁니다. 빈 리스트의 앞면 또는 뒷면 제거는 엔진 쪽에서 호출하지 않도록 하며, 호출 시에는 명시적인 예외를 던지는 것이 안전합니다.

## 5. Chained HashMap

각 버켓은 별도의 연결 리스트를 가진다. 즉, 해시 충돌 시 다른 버켓을 탐색하는 방식이 아니라 해당 버켓의 체인을 선형 탐색하는 방식이 반드시 사용된다.

해시 함수는 key를 UTF-8로 인코딩한 바이트열에 대해 직접 구현한다. 예를 들면 FNV-1a 변형을 사용할 수 있다.

```text
h = 2166136261
for byte in key.encode("utf-8"):
    h = (h ^ byte) * 1099511628211 & 0xFFFFFFFFFFFFFFFF
bucket_index = h % bucket_count
```

Python 내장 `hash()`는 사용하지 않는다. 해시 결과가 같은 key끼리는 결국 동일 키가 될 때만 같은 저장 슬롯을 차지하고, 그 외에는 체인 안에서 간단히 정합성을 확인하면 된다. 동일한 해시 함수 결과를 쓰는 테스트를 작성할 때는, 관련 bucket을 분리할 수 있는 만큼 직접 bucket chain을 압축해 보는 것도 유용하다.

버킷 개수는 초기에는 고정한 작은 값에서 시작하고, 리사이즈 검사는 다음 조건을 사용한다.

- 삽입 후 `size / bucket_count > 0.75`일 때.
- 정확히 0.75에 해당하는 경우는 아직 확장하지 않는다.
- 조건을 만족하면 버킷을 2배로 늘려 기존 체인을 다시 배치한다.

재해시 과정에서는 기존 `CacheEntry`를 새로 만들거나 수정하지 않고, 동일한 entry reference를 새 bucket의 chain에 연결합니다. 그래야 `entry.lru_node`가 그대로 유효하며 TTL 이벤트도 기존 객체를 계속 가리킬 수 있다.

`get`/`put`/`remove`는 먼저 버킷을 찾고, 그 다음 버킷 내부 체인을 끝까지 탐색한다. key 비교에는 `==`를 사용한다. 전체 해시 테이블을 순회하거나 all keys를 매번 heap처럼 스캔하지 않는다.

## 6. LRU 방향과 사용 시점

이 구현에서는 다음 방향을 채택한다.

- list front = 가장 최근 접근한 항목
- list back = 가장 오래된 항목
- acquire hit(`GET`/successful overwrite) → 해당 노드의 `move_to_front`
- 메모리 초과 제거 → `remove_back` (or otherwise pop the oldest node)

- `DEL` success: remove both places; no "recent use" update.
- `EXPIRE`/`TTL` expiration: remove if expired but don't promote the node.
- the cache `EXISTS` command: does not update recency.

The reason for fixing this direction is that eviction must remove the least recently *used* value. A common bug is promoting a node while deleting it, or replacing an existing node with a new one and leaving the old node in the LRU list. Both create an apparent duplicate entry.

## 7. TTL semantics

`expire_at` is only set when TTL exists. `expire_serial` is used just for heap consistency, not for TTL return values. The heap contains tuples `(expire_at, expire_serial, key)` and automatically maintains the smallest expiry by heap invariant. This is a min-heap, not a list sorted on each insertion. In `EXPIRE`, if `seconds <= 0`, treat as immediate expiration and delete; do not push additional events. For positive seconds, store absolute deadline `time.time() + seconds`, push the tuple, and update entry.

When an expired entry is encountered:

- `GET key` must purify it first: remove hashmap entry and LRU node, then return `(nil)`. Do not call `move_to_front`; this cleanup is not an access.
- `EXPIRE key` on an expired key behaves as nonexistent.
- `TTL key` queries current metadata; expired key is absent.

An entry is expired when `now >= expire_at`. A heap event is considered due when `expire_at <= now`. The same boundary rule should be used by TTL and GET handling; otherwise a key can remain visible for another instant after its expiration time.

The lazy deletion approach is acceptable: deleted entries don't need to be removed from heap immediately. But stale entries in the heap must not resurrect deleted keys. The `expire_serial` token prevents that.

## 8. READ / WRITE / DELETE

**`SET key value`**

1. Read the existing entry, if any, and keep it unchanged for now.
2. Compute the new entry's single-entry byte size. If `maxmemory > 0` and this size alone is greater than `maxmemory`, emit the OOM error immediately. Do not remove the old value or change the LRU list.
3. Otherwise, if a live entry exists, remove it from the hashmap and LRU list and subtract its bytes from `used_memory`.
4. Create the replacement entry with `expire_at=None` and `expire_serial=None`; insert it into the hashmap and place its node at the LRU front.
5. Add the new entry's bytes to `used_memory`.
6. While `maxmemory > 0` and `used_memory > maxmemory`, evict the oldest LRU entries as specified below.
7. Print `OK` only after a successful insertion.

Do not update the stored value in place while preserving the old TTL metadata. Doing so produces the surprising behavior in which a new `SET` appears to keep the previous expiration.

**`GET key`**

- If key exists and not expired, move LRU node to front and return `"` + value + `"`.
- If no or expired, return `(nil)` after cleanup if expired.

**`EXPIRE key seconds`**

- Missing key: `(integer) 0`.
- If existing and `seconds <= 0`: remove key and return `(integer) 1`.
- If existing and positive: set new expiry and event; `(integer) 1`.
- It is not the same behavior as "return -2 if absent"; use 0 because the spec says integer.

**`DEL key`**

- Find and remove from both index and LRU, and child TTL. Return `(integer) 1` if existed, `(integer) 0` otherwise.
- Does not increment `evicted_keys`.

**`EXISTS key`**

- Return `(integer) 1` if present and not expired, `(integer) 0` otherwise. It may be implemented as `keys()` but must not mutate except deleting expired entries.

**`DBSIZE`**

- Return `(integer) N`, where N is the number of keys in hashmap. Dynamic iteration not needed. Do not double-count or report raw pointer count.

**`KEYS`**

- Return all keys. Every key is quoted and the format can be one per line. Sorting/order not specified.
- When no keys exist, print `(empty array)` rather than an empty line.

## 9. Memory calculation

A call to `CONFIG SET maxmemory <bytes>` changes only the configured limit. The value must be an integer greater than or equal to zero; negative values produce the standard integer error. Lowering the limit does not by itself remove existing keys; the limit is enforced on the next `SET`. Setting the limit back to `0` means unlimited.

`INFO memory` expects at least three numbers:

```text
used_memory:<count>
maxmemory:<count>
evicted_keys:<count>
```

These are derived from:

- `used_memory`: sum of the UTF-8 byte lengths of all live keys and values. That includes every key and value that is currently stored by its entry. Ignore metadata and Python object overhead.
- `maxmemory`: current limit in bytes. `0` means unlimited.
- `evicted_keys`: cumulative number of entries removed by LRU/capacity enforcement.

It is not acceptable to use `len(key)` (Python codepoints) for the byte count; use `len(key.encode("utf-8"))`. Example: "한" uses 3 bytes in UTF-8 although its codepoint count is 1.

### 9.1 Eviction loop with running bytes

Before insertion, reject if the new entry alone is over max. Otherwise insert and loop. The loop can evict entries before or after the new one; policy says oldest first. In the simplest correct implementation, remove from LRU tail, then remove key from hashmap, then subtract bytes, increment `evicted`, repeat while over. Do not let `used_memory` go below zero. Widening the total by replacing an existing value must not retain the old value as well; subtract old bytes before adding new ones.

The counter `evicted_keys` is cumulative for the process. DELETE and TTL expiry do not increment it. OOM does not as well. On OOM, if the old value had been removed early, the store is corrupted; avoid that by checking size first.

## 9.2 Scope discipline

Keep scope minimal. Commands not in the list should produce an unknown-command error rather than silently working. `INFO memory` agreeing with three metrics is enough; don't need redis keywords like `used_memory_human` unless free. Extra output on success is risky. Every module should expose only necessary behavior.


## 10. Operation and test order

1. Scaffold the files and smoke-test that the REPL starts.
2. Implement `doubly_linked_list.py`; test insertion and removal at both ends plus `move_to_front`.
3. Implement `chained_hash_map.py`; test duplicate keys, update-in-place, and a deliberate hash collision.
4. Implement `min_heap.py`; test that repeated `pop` yields ascending expiry times.
5. Wire `SET`, `GET`, `DEL`, `EXISTS`, `DBSIZE`, `KEYS` into the engine.
6. Add TTL behavior and test with a short sleep rather than a background thread.
7. Add UTF-8 byte accounting, `CONFIG SET maxmemory`, `INFO memory`, and eviction.
8. Finish line parsing and error responses, then run the end-to-end scenario.

## 11. Completion checklist

- `SET` new key returns `OK`.
- `GET` existing key returns quoted value; missing key returns `(nil)`.
- `DEL` removes from both stores; `EXISTS` matches.
- `DBSIZE` and `KEYS` reflect current map.
- `EXPIRE` sets TTL; `TTL` returns Unix-relative integer; expired key is invisible.
- `CONFIG SET maxmemory` can change behavior; invalid integer prints error.
- `INFO memory` shows used_memory computed by UTF-8 bytes, maxmemory, and evicted_keys.
- Eviction chooses the oldest LRU entry and updates counters consistently.
- Every error is printed as `(error) ...` without an internal traceback.
- `exit` and `quit` terminate cleanly with no extra output.

검증은 외부 패키지가 필요 없는 `python3 -m unittest discover -s tests -v` 명령으로 수행한다.
