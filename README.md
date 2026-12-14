<div align="center">

# Mini Redis

**Python 표준 라이브러리만으로 해시맵 · 이중 연결 리스트 · 최소 힙을 직접 구현한<br/>CLI 기반 인메모리 Key-Value 저장소**

<br/>

![Python](https://img.shields.io/badge/Python-3.8%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![Zero Dependencies](https://img.shields.io/badge/Dependencies-Zero-DC382D?style=for-the-badge&logo=redis&logoColor=white)
![Core](https://img.shields.io/badge/Core-HashMap%20%C2%B7%20DLL%20%C2%B7%20MinHeap-1E293B?style=for-the-badge)
![Tests](https://img.shields.io/badge/Unit%20Tests-52%20Passed-16A34A?style=for-the-badge&logo=pytest&logoColor=white)

<br/>

[핵심 특징](#핵심-특징) ·
[빠른 시작](#빠른-시작) ·
[아키텍처](#아키텍처) ·
[지원 명령어](#지원-명령어) ·
[내부 동작 원리](#내부-동작-원리) ·
[확장 설계](#확장-설계) ·
[보너스 자료구조](#보너스-자료구조) ·
[프로젝트 구조](#프로젝트-구조) ·
[테스트](#테스트)

</div>

---

## 핵심 특징

| 영역 | 구현 내용 |
| :--- | :--- |
| **핵심 자료구조 직접 구현** | Python 내장 `dict`, `set`, `collections`, `heapq`를 사용하지 않고 **체이닝 해시맵**, **이중 연결 리스트**, **이진 최소 힙**을 직접 구현 |
| **Min-Heap 기반 TTL 만료** | `(expire_at, expire_serial, key)` 튜플과 **지연 삭제(Lazy Deletion)** 로 TTL 재설정 시 오래된 만료 이벤트를 안전하게 폐기 |
| **O(1) LRU 캐시 & 메모리 제한** | `maxmemory` 초과 시 가장 오래 사용하지 않은 항목을 `O(1)`로 축출하며 **UTF-8 인코딩 바이트 수** 기준으로 메모리 사용량을 추적 |
| **인프로세스 Pub/Sub** | 단일 프로세스 내 채널 구독·발행(`SUBSCRIBE` / `PUBLISH`)을 지원하며 콜백 즉시 전달과 FIFO 버퍼 모드를 모두 제공 |
| **SOLID & 테스트 친화적 설계** | `clock`, 저장소, `PubSubManager`, `reader/writer`를 외부 주입해 실제 시간과 콘솔 I/O 없이 결정론적 단위 테스트 가능 |

> [!NOTE]
> **구현 범위**: 네트워크 소켓, 파일 영속성(RDB/AOF), 멀티스레딩은 현재 과제 범위에서 제외하고 핵심 자료구조와 인메모리 저장소 엔진의 불변식에 집중했습니다. 대규모 확장과 정책 전환 방향은 [확장 설계](#확장-설계)와 [`docs/EXTENSION_DESIGN.md`](docs/EXTENSION_DESIGN.md)에 별도로 정리했습니다.

---

## 빠른 시작

### 실행

Python **3.8 이상** 환경에서 외부 패키지 설치 없이 바로 실행할 수 있습니다.

```bash
python3 mini_redis.py
```

### 대화형 세션 예시

<details open>
<summary><b>1. 기본 저장 · 조회 · 따옴표 공백 처리 · TTL</b></summary>

```text
mini-redis> SET user:1 "hello world"
OK
mini-redis> GET user:1
"hello world"
mini-redis> EXISTS user:1
(integer) 1
mini-redis> EXPIRE user:1 60
(integer) 1
mini-redis> TTL user:1
(integer) 60
mini-redis> KEYS
1. "user:1"
mini-redis> DBSIZE
(integer) 1
```

</details>

<details open>
<summary><b>2. 메모리 제한(maxmemory) 및 LRU 자동 축출</b></summary>

```text
mini-redis> CONFIG SET maxmemory 16
OK
mini-redis> SET k1 "123456"
OK
mini-redis> SET k2 "abcdef"
OK
mini-redis> GET k1
"123456"
mini-redis> SET k3 "xyz123"
OK
mini-redis> GET k2
(nil)
mini-redis> INFO memory
used_memory:16
maxmemory:16
evicted_keys:1
```

</details>

<details>
<summary><b>3. 채널 구독(SUBSCRIBE) 및 메시지 발행(PUBLISH)</b></summary>

```text
mini-redis> SUBSCRIBE news
Subscribed to channel "news"
mini-redis> PUBLISH news "hello subscribers"
message "news" "hello subscribers"
(integer) 1
mini-redis> quit
```

</details>

---

## 아키텍처

객체 생성과 조립은 진입점(`mini_redis.py`)에 집중하고, 입출력 · 명령 해석 · 저장소 엔진 · 자료구조 계층의 책임을 분리했습니다.

```mermaid
flowchart TB
    Entry["mini_redis.py — Composition Root"]

    subgraph CLI ["CLI Layer"]
        REPL["run_repl — Injectable reader / writer"]
        Proc["CommandProcessor — Tokenizer & HashMap Router"]
    end

    subgraph Core ["Storage Engine & Messaging"]
        Engine["MiniRedis — TTL · LRU · Memory Policy"]
        PubSub["PubSubManager — Channel Subscriptions"]
        Clock["clock() — Injectable Time Source"]
    end

    subgraph DS ["From-Scratch Core Data Structures"]
        HashMap["ChainedHashMap — FNV Hash · Rehash > 0.75"]
        DLL["DoublyLinkedList — MRU / LRU · Owner Check"]
        Heap["MinHeap — expire_at, serial, key"]
    end

    Entry --> REPL
    Entry --> Proc
    Entry --> Engine
    Entry --> PubSub

    REPL <--> Proc
    Proc --> Engine
    Proc --> PubSub

    Engine --> HashMap
    Engine --> DLL
    Engine --> Heap
    Engine -.-> Clock
```

### 객체 지향 설계 원칙 (SOLID)

| 원칙 | 적용 방식 |
| :--- | :--- |
| **SRP (단일 책임)** | `MiniRedis`(저장소 정책), `CommandProcessor`(검증·출력 포맷), `run_repl`(I/O 루프), 각 자료구조 모듈(불변식), `mini_redis.py`(조립)로 역할 분리 |
| **OCP (개방-폐쇄)** | `CommandProcessor`가 자체 구현한 `ChainedHashMap`에 명령 핸들러를 등록해 기존 REPL 루프를 수정하지 않고 새 명령 확장 가능 |
| **LSP & 계약 안정성** | 불필요한 상속 계층 대신 명확한 행위 계약 유지 (`LinkedListNode._owner` 검증으로 타 리스트·삭제 노드 조작 시 `ValueError`) |
| **ISP (인터페이스 분리)** | 내부 엔트리 구조 `CacheEntry`를 비공개로 캡슐화하고, CLI는 `MiniRedis`의 명령 단위 공개 메서드만 호출 |
| **DIP (의존 역전)** | 시계(`clock`), 저장소(`store`), Pub/Sub(`pubsub`), 입출력(`reader`/`writer`)을 외부에서 주입받아 테스트 격리 |

---

## 지원 명령어

> [!TIP]
> 명령어는 대소문자를 구분하지 않습니다(`set`, `SET` 모두 허용). 공백이 포함된 키와 값은 큰따옴표(`"..."`)로 감쌀 수 있으며, `""`는 빈 문자열 값으로 유지됩니다.

### 키-값 조작

| 명령어 | 설명 | 반환 형식 |
| :--- | :--- | :--- |
| `SET key value` | 문자열 값 저장 또는 덮어쓰기 (기존 TTL 초기화, `maxmemory` 초과 시 LRU 축출) | `OK` 또는 `(error) OOM ...` |
| `GET key` | 키의 값 조회 및 성공 시 LRU 맨 앞(MRU)으로 승격 | `"value"` 또는 `(nil)` |
| `DEL key` | 키 삭제 | `(integer) 1` (삭제) / `(integer) 0` (없음) |
| `EXISTS key` | 유효한 키 존재 여부 확인 (LRU 순서 불변) | `(integer) 1` / `(integer) 0` |
| `DBSIZE` | 만료 항목 정리 후 현재 저장된 유효 키 수 반환 | `(integer) N` |
| `KEYS` | 현재 저장된 모든 유효 키 목록 반환 (LRU 순서 불변) | `1. "key"` ... 또는 `(empty array)` |

### 만료 시간 (TTL)

| 명령어 | 설명 | 반환 형식 |
| :--- | :--- | :--- |
| `EXPIRE key seconds` | 절대 만료 시각 기반 TTL 설정 (`0` 이하 지정 시 즉시 삭제) | `(integer) 1` (성공) / `(integer) 0` (키 없음) |
| `TTL key` | 남은 만료 시간(올림 정수 초) 조회 | 양수(초) / `-1` (TTL 없음) / `-2` (키 없음) |

### 메모리 관리 · Pub/Sub · 세션

| 명령어 | 설명 | 반환 형식 |
| :--- | :--- | :--- |
| `CONFIG SET maxmemory bytes` | 최대 허용 메모리(바이트) 설정 (`0`은 무제한) | `OK` |
| `INFO memory` | `used_memory`, `maxmemory`, `evicted_keys` 지표 출력 | `key:value` 3줄 |
| `SUBSCRIBE channel` | 지정한 채널에 CLI 출력 콜백 등록 | `Subscribed to channel "<channel>"` |
| `PUBLISH channel message` | 채널의 모든 구독자에게 메시지 전달 | 전달 메시지 + `(integer) N` |
| `exit` / `quit` | 대화형 REPL 세션 종료 | — |

---

## 내부 동작 원리

### 핵심 자료구조 및 시간 복잡도

| 자료구조 | 모듈 | 내부 구현 특징 | 주요 연산 복잡도 |
| :--- | :--- | :--- | :--- |
| **ChainedHashMap** | [`modules/chained_hash_map.py`](modules/chained_hash_map.py) | UTF-8 바이트 대상 FNV 계열 해시 · 초기 버킷 `8` · 체이닝(`DoublyLinkedList`) · 적재율 `> 0.75` 시 2배 재해시 | `put` / `get` / `remove`: 평균 `O(1)` |
| **DoublyLinkedList** | [`modules/doubly_linked_list.py`](modules/doubly_linked_list.py) | `head`(MRU) / `tail`(LRU) 포인터 · `move_to_front` 노드 재사용 · `_owner` 소유권 검증 | `insert_*` / `remove_node` / `move_to_front`: `O(1)` |
| **MinHeap** | [`modules/min_heap.py`](modules/min_heap.py) | 배열 기반 이진 최소 힙 · `(expire_at, expire_serial, key)` 정렬 | `push` / `pop`: `O(log N)`, `peek`: `O(1)` |

### 엔진 핵심 불변식

| 항목 | 불변식 및 동작 규칙 |
| :--- | :--- |
| **LRU 순서 유지** | 리스트의 `head`가 MRU, `tail`이 LRU입니다. **성공한 `GET`만** 항목을 맨 앞으로 이동하며, 만료 확인 · `EXISTS` · `TTL` · `KEYS`는 순서를 변경하지 않습니다. |
| **TTL 지연 삭제** | `EXPIRE` 호출마다 `expire_serial`을 단조 증가시킵니다. 힙 최상단 이벤트의 `(expire_at, expire_serial)`이 현재 엔트리와 다르면 오래된 이벤트로 폐기하고, `now >= expire_at`일 때만 만료 제거합니다. |
| **UTF-8 메모리 & OOM 원자성** | 항목 크기는 `len(key.encode("utf-8")) + len(value.encode("utf-8"))` 바이트로 계산합니다. 단일 신규 항목이 `maxmemory`보다 크면 기존 상태를 바꾸지 않고 `MemoryLimitError`를 반환합니다. |
| **단일 제거 경로 & 축출 집계** | `used_memory`, `maxmemory`, `evicted_keys`는 읽기 전용 프로퍼티입니다. 모든 삭제는 단일 제거 경로를 거치며, 명시적 `DEL`과 TTL 만료는 제외하고 **LRU 축출만 `evicted_keys`를 증가**시킵니다. |

---

## 확장 설계

현재 구현의 결정론적 채점 기준을 유지하면서, 정책 전환과 대규모 워크로드로 확장하기 위한 아키텍처를 별도 설계 문서로 정리했습니다.

| 확장 주제 | 핵심 설계 방향 |
| :--- | :--- |
| **LRU → LFU 전환** | `FrequencyBucket` + `frequency_order` + `min_frequency` 기반 `O(1)` 빈도 버킷(동률 LRU), `EvictionPolicy` 계약 분리, 지연 빈도 노화(Decay), 최소 힙 대안(`O(log N)`) 비교 |
| **100,000+ 규모 확장** | `cProfile` · `tracemalloc` · `gc` 기준 프로파일링, 점진적 재해시(Incremental Rehash), 커서 기반 `SCAN`, 2의 거듭제곱 샤딩, `asyncio` 비동기 I/O + backpressure, 샤드별 멀티프로세스 병렬화 |
| **실메모리 모델 & 채점 보정** | 논리 기준(`used_memory_payload`)과 객체 그래프·슬롯·컨테이너·TTL 힙 오버헤드(`process_memory_delta`) 분리, empty-engine baseline 측정, `overhead_per_key`·`amplification` 및 `MAD` 기반 허용 오차 보정 |

> 전체 설계와 단계별 검증 기준은 [`docs/EXTENSION_DESIGN.md`](docs/EXTENSION_DESIGN.md)에서 확인할 수 있습니다.

---

## 보너스 자료구조

핵심 저장소 엔진 외에도 선형·비선형 기초 자료구조와 인프로세스 Pub/Sub을 독립 모듈로 구현했습니다.

| 모듈 | 클래스 | 핵심 구현 포인트 |
| :--- | :--- | :--- |
| [`modules/dynamic_array.py`](modules/dynamic_array.py) | `DynamicArray` | 초기 용량 `8`, 포화 시 2배 확장(`_grow`), 인덱스 경계 검증 및 슬롯 참조 정리 |
| [`modules/stack_queue_deque.py`](modules/stack_queue_deque.py) | `Stack`, `Queue`, `Deque` | `DynamicArray` 기반 LIFO `Stack` / 읽기 포인터(`_head`) 기반 FIFO `Queue` / 양방향 `Deque` |
| [`modules/binary_tree.py`](modules/binary_tree.py) | `TreeNode`, `BinaryTree` | 전위(`preorder`), 중위(`inorder`), 후위(`postorder`), 레벨 순회(`level_order`) |
| [`modules/bst.py`](modules/bst.py) | `BSTNode`, `BinarySearchTree` | 중복 방지 `insert`, 재귀 `contains`, 중위 후속자 기반 `delete`, 오름차순 `inorder` |
| [`modules/pubsub.py`](modules/pubsub.py) | `Subscription`, `PubSubManager` | 채널별 구독/해제/발행, 콜백 즉시 전달 및 무콜백 FIFO 버퍼링 |

---

## 프로젝트 구조

### 문서 안내

| 문서 | 설명 |
| :--- | :--- |
| [`docs/PROJECT_GUIDE.md`](docs/PROJECT_GUIDE.md) | 프로젝트 설명 순서, 명령 처리 흐름, 발표 구성과 수동 검증 시나리오 |
| [`docs/MINI_REDIS_HANDOFF.md`](docs/MINI_REDIS_HANDOFF.md) | 구현 제약, SOLID 설계 원칙, 핵심 불변식 및 검증 항목 정리 |
| [`docs/EXTENSION_DESIGN.md`](docs/EXTENSION_DESIGN.md) | LFU 전환, 100,000+ 규모 확장, 실메모리 측정 및 채점 보정 설계 |
| [`docs/STACK_QUEUE_DEQUE.md`](docs/STACK_QUEUE_DEQUE.md) | 스택 · 큐 · 덱 구현 구조 비교 및 연산별 시간 복잡도 분석 |

### 디렉터리 트리

```text
week5-1/
├── mini_redis.py                  # 실행 진입점 (의존 객체 생성 및 REPL 조립)
├── README.md
├── modules/
│   ├── __init__.py
│   ├── engine.py                  # MiniRedis 엔진 (TTL · LRU · 메모리 정책)
│   ├── cli.py                     # Tokenizer · CommandProcessor · run_repl
│   ├── chained_hash_map.py        # FNV 계열 해시 기반 체이닝 해시맵
│   ├── doubly_linked_list.py      # 노드 소유권 검증 이중 연결 리스트
│   ├── min_heap.py                # 이진 최소 힙
│   ├── pubsub.py                  # 인프로세스 발행/구독 관리자
│   ├── dynamic_array.py           # 2배 확장 동적 배열
│   ├── stack_queue_deque.py       # Stack · Queue · Deque
│   ├── binary_tree.py             # 일반 이진 트리 및 4종 순회
│   └── bst.py                     # 이진 탐색 트리 (삽입 · 탐색 · 삭제)
├── docs/
│   ├── PROJECT_GUIDE.md            # 프로젝트 설명 · 발표 · 수동 검증 시나리오
│   ├── MINI_REDIS_HANDOFF.md      # 설계 원칙 · 불변식 · 구현 인수인계
│   ├── EXTENSION_DESIGN.md        # LFU · 100k 확장 · 실메모리 모델 설계
│   └── STACK_QUEUE_DEQUE.md       # 스택 · 큐 · 덱 비교 및 복잡도 분석
└── tests/
    ├── __init__.py
    ├── test_chained_hash_map.py   # 해시 충돌 · 교체 · 삭제 · 리해시 검증
    ├── test_doubly_linked_list.py # 양 끝 연산 · move_to_front · 노드 소유권 검증
    ├── test_min_heap.py           # 힙 정렬 불변식 · 빈 힙 예외 검증
    ├── test_engine.py             # TTL · LRU · UTF-8 바이트 계산 · OOM 원자성 검증
    ├── test_cli.py                # 토크나이저 · 명령어 출력 · 주입 I/O 검증
    └── test_bonus_structures.py   # 동적 배열 · Stack/Queue/Deque · 트리 · BST · Pub/Sub 검증
```

---

## 테스트

Python 표준 `unittest`로 **총 52개의 단위 테스트**를 실행해 전체 모듈의 동작과 경계 조건을 검증합니다.

```bash
python3 -m unittest discover -s tests -v
```

| 테스트 스위트 | 테스트 수 | 주요 검증 대상 |
| :--- | :---: | :--- |
| [`tests/test_chained_hash_map.py`](tests/test_chained_hash_map.py) | `6` | 해시 충돌 체이닝, 값 교체/삭제, 리해시 데이터 보존, `clear` 재사용 |
| [`tests/test_doubly_linked_list.py`](tests/test_doubly_linked_list.py) | `8` | 양 끝 삽입/삭제, 단일 노드 경계, `move_to_front` 동일성 유지, 타 리스트·삭제 노드 거부 |
| [`tests/test_min_heap.py`](tests/test_min_heap.py) | `4` | 힙 순서 복원, `peek` 비파괴 동작, 빈 힙 `IndexError` |
| [`tests/test_engine.py`](tests/test_engine.py) | `15` | 가짜 시계(`clock`) 기반 TTL 경계·Stale Event, LRU 승격/축출, UTF-8 메모리 계산, OOM 원자성 |
| [`tests/test_cli.py`](tests/test_cli.py) | `10` | 따옴표 토크나이징, 잘못된 UTF-8/닫히지 않은 따옴표 오류, OOM 출력, Ctrl+C 종료, 주입 I/O REPL 흐름 |
| [`tests/test_bonus_structures.py`](tests/test_bonus_structures.py) | `9` | `DynamicArray`, `Stack`, `Queue`, `Deque`, `BinaryTree`, `BinarySearchTree`, `PubSubManager` |
| **합계** | **52** | **전체 통과 (`OK`)** |
