# Mini Redis 설명 및 검증 가이드

[README로 돌아가기](../README.md) ·
[구현 인수인계](MINI_REDIS_HANDOFF.md) ·
[확장 설계](EXTENSION_DESIGN.md) ·
[선형 자료구조 비교](STACK_QUEUE_DEQUE.md)

이 문서는 Mini Redis의 전체 구성을 처음 접하는 사람이 프로젝트를 다른 사람에게 설명하고, 핵심 요구사항이 실제로 동작하는지 시연할 수 있도록 작성한 발표·검증 가이드입니다.

## 1. 프로젝트를 한 문장으로 설명하기

> Python 내장 `dict`, `set`, `collections`, `heapq`에 의존하지 않고 체이닝 해시맵, 이중 연결 리스트, 최소 힙을 직접 구현해 TTL, LRU, 메모리 제한을 제공하는 CLI 기반 인메모리 Key-Value 저장소입니다.

이 설명에서 강조할 핵심은 다음 세 가지입니다.

- 값을 저장하는 해시맵을 직접 구현했습니다.
- 최근 사용 순서와 메모리 축출을 이중 연결 리스트로 O(1)에 처리합니다.
- 만료 예정 항목을 최소 힙으로 관리하고 오래된 TTL 이벤트를 안전하게 무시합니다.

## 2. 발표할 때 권장하는 설명 순서

### 2.1 문제와 범위

먼저 이 프로젝트가 Redis 전체를 복제한 것이 아니라 핵심 자료구조와 정책을 학습하기 위한 인메모리 저장소임을 설명합니다.

- 구현 범위: 문자열 키-값, TTL, LRU, 메모리 제한, Pub/Sub, CLI
- 제외 범위: 네트워크 서버, 파일 영속성, 멀티스레딩
- 제약 사항: 핵심 저장소에 Python 내장 해시맵과 힙을 사용하지 않음

### 2.2 전체 아키텍처

```mermaid
flowchart LR
    User[사용자 입력]
    Entry[mini_redis.py]
    REPL[run_repl]
    Processor[CommandProcessor]
    Engine[MiniRedis]
    PubSub[PubSubManager]
    HashMap[ChainedHashMap]
    LRU[DoublyLinkedList]
    Heap[MinHeap]

    User --> REPL
    Entry --> REPL
    Entry --> Processor
    Entry --> Engine
    Entry --> PubSub
    REPL --> Processor
    Processor --> Engine
    Processor --> PubSub
    Engine --> HashMap
    Engine --> LRU
    Engine --> Heap
```

설명할 때는 다음 흐름을 사용합니다.

1. `mini_redis.py`가 저장소, Pub/Sub, 명령 처리기를 생성합니다.
2. `run_repl`이 입력을 읽고 출력하는 루프만 담당합니다.
3. `CommandProcessor`가 입력을 토큰화하고 명령 처리기를 찾습니다.
4. `MiniRedis`가 저장소의 TTL, LRU, 메모리 불변식을 조정합니다.
5. 해시맵, 연결 리스트, 최소 힙이 각각 인덱스, 최근 사용 순서, 만료 순서를 담당합니다.

### 2.3 왜 객체를 나눴는가

| 객체 | 책임 | 설명 포인트 |
| :--- | :--- | :--- |
| `mini_redis.py` | 의존 객체 조립 | 객체 생성 위치를 한 곳에 모은 Composition Root |
| `run_repl` | 입출력 반복 | 저장소 규칙을 모르고 입력과 출력만 조정 |
| `CommandProcessor` | 파싱·검증·출력 형식 | 명령을 저장소 메서드로 변환 |
| `MiniRedis` | 저장소 정책 조정 | TTL, LRU, 메모리 계산의 일관성 유지 |
| `ChainedHashMap` | 키 조회 | 평균 O(1) 조회와 충돌 체이닝 |
| `DoublyLinkedList` | 순서 관리 | 노드 이동과 삭제를 O(1)에 처리 |
| `MinHeap` | 만료 순서 관리 | 가장 빠른 만료 이벤트를 O(1)에 확인 |
| `PubSubManager` | 메시지 전달 | 채널 구독자에게 콜백 또는 FIFO 방식으로 전달 |

이 구조는 입출력, 명령 처리, 저장소 정책, 자료구조를 분리해 각 계층을 독립적으로 테스트할 수 있게 합니다.

## 3. 디렉터리와 파일을 읽는 순서

프로젝트를 처음 읽을 때 다음 순서를 권장합니다.

```text
1. mini_redis.py
2. modules/cli.py
3. modules/engine.py
4. modules/chained_hash_map.py
5. modules/doubly_linked_list.py
6. modules/min_heap.py
7. modules/pubsub.py
8. tests/
```

### 3.1 루트

| 파일 | 역할 |
| :--- | :--- |
| `mini_redis.py` | 실행 진입점이며 실제 객체를 생성하고 연결 |
| `README.md` | 기능, 사용법, 아키텍처와 프로젝트 전체 소개 |

### 3.2 `modules/`

| 파일 | 역할 |
| :--- | :--- |
| `cli.py` | 토큰화, 정수 파싱, 명령 라우팅, REPL |
| `engine.py` | 문자열 저장, TTL, LRU, 메모리 제한 |
| `chained_hash_map.py` | FNV 계열 해시와 체이닝 충돌 처리 |
| `doubly_linked_list.py` | LRU와 버킷 체인을 위한 이중 연결 리스트 |
| `min_heap.py` | TTL 이벤트용 이진 최소 힙 |
| `pubsub.py` | 인프로세스 채널 발행·구독 |
| `dynamic_array.py` | 용량을 두 배로 늘리는 동적 배열 |
| `stack_queue_deque.py` | Stack, Queue, Deque 구현 |
| `binary_tree.py` | 일반 이진 트리와 네 가지 순회 |
| `bst.py` | 이진 탐색 트리 삽입, 탐색, 삭제 |

### 3.3 `tests/`

자료구조별 단위 테스트와 CLI·엔진 통합 테스트가 분리되어 있습니다. 어떤 동작을 보장하는지 빠르게 확인하려면 구현 파일과 같은 이름의 테스트 파일을 함께 읽습니다.

## 4. 핵심 데이터 모델

엔진은 하나의 키-값 항목을 `CacheEntry`로 관리합니다.

```text
CacheEntry
├── key: 문자열 키
├── value: 문자열 값
├── expire_at: 절대 만료 시각 또는 None
├── expire_serial: 현재 TTL 이벤트 식별 번호
└── lru_node: LRU 리스트 노드 참조
```

같은 `CacheEntry` 객체가 해시맵의 값이면서 LRU 리스트의 노드 데이터가 됩니다. 따라서 키를 조회한 뒤 별도 검색 없이 `lru_node`를 사용해 O(1)에 최근 사용 위치를 변경할 수 있습니다.

## 5. 명령별 내부 처리 흐름

### 5.1 `SET key value`

```text
입력 파싱
  -> 기존 키와 만료 항목 확인
  -> UTF-8 기준 새 항목 크기 계산
  -> 단일 항목이 maxmemory보다 크면 상태 변경 없이 OOM
  -> 기존 항목이 있으면 해시맵·LRU·메모리에서 제거
  -> 새 CacheEntry를 해시맵과 LRU 맨 앞에 삽입
  -> 총 메모리가 maxmemory를 초과하면 LRU 꼬리부터 제거
```

중요한 점은 OOM 여부를 기존 값 삭제보다 먼저 확인한다는 것입니다. 실패한 `SET`이 기존 데이터를 잃게 만들지 않습니다.

### 5.2 `GET key`

```text
TTL 힙에서 만료 이벤트 정리
  -> 해시맵 조회
  -> 없거나 만료됐으면 (nil)
  -> 존재하면 LRU 노드를 맨 앞으로 이동
  -> 값 반환
```

성공한 `GET`만 최근 사용 순서를 변경합니다. `EXISTS`, `TTL`, `KEYS`는 순서를 바꾸지 않습니다.

### 5.3 `EXPIRE key seconds`와 `TTL key`

```text
EXPIRE
  -> 현재 시각 + seconds로 expire_at 계산
  -> expire_serial 증가
  -> (expire_at, expire_serial, key)를 최소 힙에 삽입

TTL
  -> 만료 여부 정리
  -> TTL 없음: -1
  -> 키 없음: -2
  -> 남은 시간: 올림한 양수 초
```

같은 키에 `EXPIRE`를 여러 번 호출하면 이전 힙 이벤트는 남을 수 있습니다. 엔진은 힙 이벤트의 serial과 현재 엔트리의 serial을 비교해 오래된 이벤트가 새 TTL을 삭제하지 못하게 합니다.

### 5.4 메모리 제한과 LRU

항목 크기는 다음 공식으로 계산합니다.

```text
entry_size = len(key.encode("utf-8")) + len(value.encode("utf-8"))
```

- LRU 리스트 맨 앞: 가장 최근에 사용한 항목
- LRU 리스트 맨 뒤: 가장 오래 사용하지 않은 항목
- 메모리 초과 시 맨 뒤부터 제거
- 명시적 `DEL`과 TTL 만료는 `evicted_keys`를 증가시키지 않음
- 메모리 초과에 의한 LRU 제거만 `evicted_keys` 증가

## 6. 반드시 설명해야 하는 불변식

| 불변식 | 깨졌을 때 발생하는 문제 |
| :--- | :--- |
| 해시맵의 항목과 LRU 노드는 항상 함께 존재 | 삭제된 키가 LRU에 남거나 메모리가 이중 차감됨 |
| `used_memory`는 살아 있는 키·값의 UTF-8 바이트 합 | OOM과 축출 시점이 잘못됨 |
| TTL serial이 현재 엔트리와 일치해야 만료 가능 | 이전 TTL 이벤트가 새 값을 삭제함 |
| LRU 제거만 `evicted_keys` 증가 | 명시적 삭제와 만료가 축출 통계를 오염시킴 |
| 외부·삭제 노드는 연결 리스트에서 조작 불가 | 리스트 크기와 포인터가 손상됨 |
| 실패한 OOM `SET`은 기존 상태를 변경하지 않음 | 저장소 원자성이 깨짐 |

## 7. 검증 전략

검증은 세 단계로 나눕니다.

### 7.1 정적 검증

- 모든 Python 파일이 컴파일되는지 확인합니다.
- 금지된 내장 자료구조가 핵심 구현에 사용되지 않았는지 확인합니다.
- 문서의 명령과 실제 CLI 출력 형식이 일치하는지 확인합니다.

```bash
python3 -m compileall -q .
```

### 7.2 자동 테스트

```bash
python3 -m unittest discover -s tests -v
```

현재 기준으로 52개 테스트가 모두 통과해야 합니다.

```text
Ran 52 tests
OK
```

### 7.3 실제 프로세스 수동 검증

```bash
python3 mini_redis.py
```

각 시나리오는 저장 상태와 `maxmemory`의 영향을 받으므로, 시나리오 사이에는 `exit` 후 프로그램을 다시 실행하는 것을 권장합니다.

## 8. 수동 검증 시나리오

### 시나리오 A: 시작, 저장, 조회, 정상 종료

**검증 목적**

- 진입점과 의존 객체 조립
- 대소문자 구분 없는 명령 처리
- 데이터가 있어도 정상 종료

```text
mini-redis> set name codyssey
OK
mini-redis> get name
"codyssey"
mini-redis> exit
```

**통과 기준**

- traceback 없이 종료합니다.
- 종료 코드는 0입니다.
- 다시 실행하면 `name`은 존재하지 않습니다. 현재 저장소는 메모리 전용이기 때문입니다.

### 시나리오 B: CRUD와 공백 문자열

```text
mini-redis> DBSIZE
(integer) 0
mini-redis> KEYS
(empty array)
mini-redis> SET user:1 "hello world"
OK
mini-redis> GET user:1
"hello world"
mini-redis> EXISTS user:1
(integer) 1
mini-redis> DEL user:1
(integer) 1
mini-redis> GET user:1
(nil)
mini-redis> DEL user:1
(integer) 0
```

**통과 기준**

- 큰따옴표 안의 공백이 하나의 값으로 유지됩니다.
- 삭제 후 조회와 존재 확인 결과가 일치합니다.

### 시나리오 C: TTL 만료

```text
mini-redis> SET temp value
OK
mini-redis> EXPIRE temp 3
(integer) 1
mini-redis> TTL temp
(integer) 3
```

3초 이상 기다린 뒤 실행합니다.

```text
mini-redis> GET temp
(nil)
mini-redis> TTL temp
(integer) -2
mini-redis> EXISTS temp
(integer) 0
```

**통과 기준**

- 즉시 확인한 TTL은 입력 속도에 따라 1~3 사이일 수 있습니다.
- 만료 후 `GET`, `TTL`, `EXISTS`가 모두 키 없음으로 일치합니다.

### 시나리오 D: 오래된 TTL 이벤트 방어

```text
mini-redis> SET token value
OK
mini-redis> EXPIRE token 2
(integer) 1
mini-redis> EXPIRE token 60
(integer) 1
```

2초 이상 기다린 뒤 실행합니다.

```text
mini-redis> GET token
"value"
mini-redis> TTL token
(integer) 58
```

**통과 기준**

- 첫 번째 TTL 이벤트가 실행될 시간이 지나도 키가 남아 있습니다.
- 정확한 TTL 숫자는 대기 시간에 따라 달라지지만 양수여야 합니다.

### 시나리오 E: LRU 축출

빈 저장소로 다시 실행한 뒤 테스트합니다.

```text
mini-redis> CONFIG SET maxmemory 6
OK
mini-redis> SET a x
OK
mini-redis> SET b y
OK
mini-redis> GET a
"x"
mini-redis> SET c z
OK
mini-redis> SET d w
OK
mini-redis> GET b
(nil)
mini-redis> GET a
"x"
mini-redis> INFO memory
used_memory:6
maxmemory:6
evicted_keys:1
```

**왜 `b`가 제거되는가**

각 항목은 키 1바이트와 값 1바이트로 2바이트입니다. `GET a`가 `a`를 MRU로 이동시키므로 `d`를 추가할 때 가장 오래 사용하지 않은 `b`가 제거됩니다.

### 시나리오 F: OOM 원자성

빈 저장소로 다시 실행한 뒤 테스트합니다.

```text
mini-redis> CONFIG SET maxmemory 4
OK
mini-redis> SET a x
OK
mini-redis> SET key value
(error) OOM command not allowed when used_memory > 'maxmemory'
mini-redis> GET a
"x"
mini-redis> INFO memory
used_memory:2
maxmemory:4
evicted_keys:0
```

**통과 기준**

- `key`와 `value`는 합계 8바이트이므로 단일 항목 제한을 초과합니다.
- OOM 이후에도 기존 `a` 값과 메모리 통계가 유지됩니다.

### 시나리오 G: UTF-8 메모리 계산

빈 저장소로 다시 실행한 뒤 테스트합니다.

```text
mini-redis> SET 한 값
OK
mini-redis> INFO memory
used_memory:6
maxmemory:0
evicted_keys:0
```

한글 한 글자는 UTF-8에서 각각 3바이트이므로 키와 값의 합은 6바이트입니다.

### 시나리오 H: Pub/Sub

```text
mini-redis> SUBSCRIBE news
Subscribed to channel "news"
mini-redis> PUBLISH news "hello subscribers"
message "news" "hello subscribers"
(integer) 1
```

같은 채널을 한 번 더 구독한 뒤 발행하면 메시지가 두 번 출력되고 전달 수가 2가 됩니다.

### 시나리오 I: 오류 처리

```text
mini-redis> SET only-key
(error) ERR wrong number of arguments for 'SET' command
mini-redis> EXPIRE key abc
(error) ERR value is not an integer or out of range
mini-redis> SET key "unfinished
(error) ERR unterminated quote
mini-redis> UNKNOWN
(error) ERR unknown command 'UNKNOWN'
```

**통과 기준**

- 잘못된 사용자 입력이 traceback으로 이어지지 않습니다.
- 모든 오류는 `(error)` 형식으로 반환됩니다.

### 시나리오 J: 인터럽트 종료

프롬프트에서 `Ctrl+C`를 입력합니다.

```text
mini-redis> ^C
```

**통과 기준**

- traceback 없이 종료합니다.
- `stderr`에 오류를 출력하지 않습니다.
- 종료 코드는 0입니다.

`Ctrl+D`, `exit`, `quit`도 정상 종료를 지원합니다.

## 9. 요구사항과 검증 시나리오 연결

| 요구사항 | 수동 시나리오 | 자동 테스트 |
| :--- | :--- | :--- |
| 문자열 저장·조회·삭제 | A, B | `test_engine`, `test_cli` |
| 따옴표와 공백 처리 | B | `test_cli` |
| TTL 만료 | C | `test_engine` |
| stale TTL 이벤트 방어 | D | `test_engine` |
| LRU 제거 | E | `test_engine` |
| UTF-8 메모리 계산 | G | `test_engine` |
| OOM 상태 원자성 | F | `test_engine`, `test_cli` |
| Pub/Sub 전달 | H | `test_bonus_structures`, `test_cli` |
| 오류와 종료 처리 | I, J | `test_cli` |
| 해시 충돌과 재해시 | 단위 테스트 중심 | `test_chained_hash_map` |
| 연결 리스트 불변식 | 단위 테스트 중심 | `test_doubly_linked_list` |
| 최소 힙 불변식 | 단위 테스트 중심 | `test_min_heap` |

## 10. 발표용 7분 데모 구성

### 0~1분: 프로젝트 목표

- 내장 자료구조 없이 Mini Redis 핵심 기능 구현
- 해시맵, LRU, TTL이 어떤 자료구조로 연결되는지 설명

### 1~3분: 아키텍처

- `mini_redis.py`부터 `CommandProcessor`, `MiniRedis`, 자료구조 순서로 설명
- `CacheEntry` 하나가 해시맵과 LRU에 함께 연결되는 구조 설명
- TTL serial이 오래된 이벤트를 막는 이유 설명

### 3~5분: 핵심 시연

1. 시나리오 B로 CRUD와 따옴표 파싱 시연
2. 시나리오 E로 `GET`이 LRU 순서를 바꾸는 모습 시연
3. 시나리오 F로 OOM 실패 후 기존 값이 유지되는 모습 시연

### 5~6분: TTL과 Pub/Sub

- TTL은 대기 시간이 필요하므로 설정 후 다른 설명을 진행하고 마지막에 만료 결과 확인
- Pub/Sub 메시지와 구독자 수 출력 시연

### 6~7분: 테스트와 확장 방향

- 52개 테스트 통과 결과 제시
- LFU 전환, 100,000개 샤딩, 실메모리 모델은 `EXTENSION_DESIGN.md`에 설계했음을 설명

## 11. 예상 질문과 답변

### 왜 Python `dict`를 사용하지 않았나요?

해시 함수, 버킷, 충돌 처리, 재해시를 직접 구현해 해시맵의 내부 동작을 학습하는 것이 과제 목표이기 때문입니다.

### LRU 제거가 왜 O(1)인가요?

각 `CacheEntry`가 자신의 LRU 노드를 직접 참조합니다. 조회 후 리스트를 다시 탐색하지 않고 해당 노드의 포인터만 재연결합니다. 제거 대상도 리스트의 꼬리 포인터로 즉시 찾습니다.

### TTL 이벤트를 삭제할 때 힙에서 바로 제거하지 않는 이유는 무엇인가요?

힙 중간 원소를 찾고 제거하려면 추가 인덱스가 필요합니다. 현재 구현은 serial을 사용한 지연 삭제로 구조를 단순하게 유지하면서 오래된 이벤트의 오동작을 방지합니다.

### `used_memory`가 실제 Python 프로세스 메모리와 같은가요?

아닙니다. 채점과 동작의 결정성을 위해 키와 값의 UTF-8 바이트만 계산합니다. 객체와 슬롯 등 실제 오버헤드 측정 방법은 `EXTENSION_DESIGN.md`에 별도로 정리했습니다.

### 프로그램을 종료하면 데이터가 왜 사라지나요?

현재 범위는 인메모리 저장소이며 파일 영속성을 구현하지 않았기 때문입니다.

### LRU 대신 LFU로 바꾸려면 어떻게 하나요?

항목별 빈도와 빈도별 LRU 버킷, 최소 빈도 포인터가 필요합니다. 엔진에서 제거 정책을 분리하는 구체적인 전환안은 `EXTENSION_DESIGN.md`에 있습니다.

### 100,000개 이상에서는 무엇이 병목인가요?

전체 재해시, 긴 충돌 체인, stale TTL 이벤트, GC, 동기 I/O가 주요 후보입니다. 점진적 재해시, 샤딩, 멀티프로세스와 비동기 I/O 적용 순서를 확장 문서에 정리했습니다.

## 12. 문제 발생 시 확인 순서

| 증상 | 확인할 내용 |
| :--- | :--- |
| 모듈 import 오류 | 프로젝트 루트에서 `python3 mini_redis.py`를 실행했는지 확인 |
| `GET` 결과가 예상과 다름 | 이전 시나리오 데이터가 남았는지 확인하고 프로그램 재시작 |
| LRU 제거 키가 예상과 다름 | 중간에 실행한 `GET`이 최근 사용 순서를 변경했는지 확인 |
| TTL 숫자가 예시와 다름 | 실제 경과 시간 때문에 정상적으로 감소한 것인지 확인 |
| `KEYS` 순서가 다름 | 키 순서는 명세에서 보장하지 않으므로 포함 여부만 확인 |
| 잘못된 UTF-8 오류 | 붙여넣기 입력에 유효하지 않은 숨은 바이트가 있는지 확인 |
| `Ctrl+C` traceback | 최신 커밋에서 `KeyboardInterrupt` 처리와 테스트가 포함됐는지 확인 |

## 13. 최종 검증 체크리스트

- [ ] `python3 mini_redis.py`가 정상 실행됩니다.
- [ ] CRUD와 큰따옴표 값이 정상 동작합니다.
- [ ] TTL 만료 후 모든 조회 명령이 키 없음으로 일치합니다.
- [ ] TTL 재설정 후 오래된 이벤트가 키를 삭제하지 않습니다.
- [ ] `GET`으로 최근 사용 순서를 바꾸면 올바른 LRU 키가 제거됩니다.
- [ ] OOM 이후 기존 값과 메모리 통계가 유지됩니다.
- [ ] 한글 키와 값의 UTF-8 바이트 수가 정확합니다.
- [ ] Pub/Sub 메시지와 구독자 수가 출력됩니다.
- [ ] 잘못된 입력이 traceback 없이 오류로 반환됩니다.
- [ ] `exit`, `quit`, `Ctrl+D`, `Ctrl+C`가 정상 종료됩니다.
- [ ] 전체 52개 자동 테스트가 통과합니다.
- [ ] Git 작업 트리에 의도하지 않은 변경이 없습니다.
