<div align="center">

# Mini Redis 구현 인수인계

**핵심 저장소 엔진 · 객체 지향 설계 · 불변식 · 검증 기준 요약**

<br/>

[README로 돌아가기](../README.md) ·
[현재 상태](#현재-상태) ·
[구현 제약](#구현-제약) ·
[파일 구성](#파일-구성) ·
[객체 지향 설계](#객체-지향-설계) ·
[핵심 불변식](#핵심-불변식) ·
[지원 명령](#지원-명령) ·
[검증 항목](#검증-항목) ·
[확장 설계](#확장-설계)

</div>

---

## 현재 상태

핵심 명령, TTL, LRU 메모리 제한과 보너스 자료구조가 구현되어 있습니다. 전체 검증은 다음 명령으로 수행합니다.

```bash
python3 -m unittest discover -s tests -v
```

---

## 구현 제약

> [!IMPORTANT]
> 핵심 자료구조는 Python 내장 컬렉션으로 대체하지 않고 직접 구현한 모듈을 사용합니다.

| 구분 | 제약 조건 |
| :--- | :--- |
| **실행 환경** | Python 3.8 이상에서 실행 |
| **직접 구현 대상** | 해시맵, 이중 연결 리스트, 최소 힙을 직접 구현 |
| **대체 금지** | 핵심 자료구조를 `dict`, `set`, `collections`, `heapq`로 대체하지 않음 |
| **제외 범위** | 네트워크, 파일 영속성, 멀티스레딩은 범위에서 제외 |
| **메모리 계산** | 키와 값의 메모리는 UTF-8 인코딩 결과의 바이트 수로 계산 |

---

## 파일 구성

```text
.
├── mini_redis.py
├── README.md
├── modules/
│   ├── __init__.py
│   ├── engine.py
│   ├── cli.py
│   ├── doubly_linked_list.py
│   ├── chained_hash_map.py
│   ├── min_heap.py
│   ├── dynamic_array.py
│   ├── stack_queue_deque.py
│   ├── binary_tree.py
│   ├── bst.py
│   └── pubsub.py
├── docs/
│   ├── PROJECT_GUIDE.md
│   ├── MINI_REDIS_HANDOFF.md
│   ├── EXTENSION_DESIGN.md
│   └── STACK_QUEUE_DEQUE.md
└── tests/
```

---

## 객체 지향 설계

### 단일 책임 원칙 (SRP)

- `MiniRedis`는 저장소의 일관성과 TTL, LRU, 메모리 정책을 조정합니다.
- `CommandProcessor`는 명령 검증, 저장소 호출, 출력 문자열 생성을 담당합니다.
- `run_repl`은 입력을 읽고 결과를 출력하는 흐름만 담당합니다.
- 각 자료구조 모듈은 자체 불변식과 연산만 관리합니다.
- `mini_redis.py`는 객체를 조립하는 실행 진입점입니다.

### 개방-폐쇄 원칙 (OCP)

`CommandProcessor`는 직접 구현한 `ChainedHashMap`에 명령 처리기를 등록합니다. 새 명령은 기존 REPL 흐름을 수정하지 않고 처리기 등록과 메서드 추가로 확장할 수 있습니다.

### 리스코프 치환과 계약 안정성 (LSP)

현재 구현은 상속 계층을 사용하지 않습니다. 대신 각 객체의 행위 계약을 명확히 유지합니다. 연결 리스트 노드는 `_owner`로 소속 리스트를 기록하며, 다른 리스트의 노드나 이미 삭제된 노드를 조작하면 `ValueError`를 발생시킵니다.

### 인터페이스 분리 원칙 (ISP)

자료구조는 필요한 최소 연산만 공개합니다. `CacheEntry`는 엔진 내부 구현이며 공개 API에서 제외합니다. CLI는 저장소 내부 구조에 접근하지 않고 `MiniRedis`의 명령 단위 메서드만 호출합니다.

### 의존 역전 원칙 (DIP)

- `MiniRedis`는 시스템 시간을 직접 고정하지 않고 `clock` 함수를 주입받을 수 있습니다.
- `CommandProcessor`는 저장소와 Pub/Sub 관리자를 외부에서 주입받습니다.
- `run_repl`은 입력 함수와 출력 함수를 주입받을 수 있습니다.
- `mini_redis.py`에서 실제 객체를 생성하고 연결합니다.

---

## 핵심 불변식

### 해시맵

- UTF-8 바이트를 대상으로 직접 구현한 FNV 계열 해시를 사용합니다.
- 충돌은 버킷별 이중 연결 리스트의 체이닝으로 처리합니다.
- 적재율이 `0.75`를 초과하면 버킷 수를 두 배로 늘려 재해시합니다.
- 해시맵은 연결 리스트의 private 상태를 직접 수정하지 않고 공개 메서드를 사용합니다.

### LRU

- 리스트의 맨 앞은 가장 최근에 사용한 항목입니다.
- 리스트의 맨 뒤는 가장 오래 사용하지 않은 항목입니다.
- 성공한 `GET`만 항목을 맨 앞으로 이동합니다.
- 만료 확인, `EXISTS`, `TTL`, `KEYS`는 최근 사용 순서를 변경하지 않습니다.

### TTL

- 최소 힙에는 `(expire_at, expire_serial, key)`를 저장합니다.
- 같은 키에 TTL을 다시 설정하면 serial 번호가 증가합니다.
- 힙의 오래된 이벤트는 현재 항목의 serial과 다르면 폐기합니다.
- `now >= expire_at`이면 만료된 것으로 처리합니다.
- 삭제된 TTL 이벤트는 힙의 맨 위에 도달했을 때 제거하는 지연 삭제 방식을 사용합니다.

### 메모리와 삭제

- `used_memory`, `maxmemory`, `evicted_keys`는 읽기 전용 프로퍼티입니다.
- 모든 삭제는 엔진의 단일 제거 경로를 사용합니다.
- 명시적 삭제와 TTL 만료는 `evicted_keys`를 증가시키지 않습니다.
- LRU 메모리 제거만 `evicted_keys`를 증가시킵니다.
- 단일 새 항목이 `maxmemory`보다 크면 기존 상태를 바꾸지 않고 OOM 오류를 반환합니다.

---

## 지원 명령

| 분류 | 명령어 |
| :--- | :--- |
| **키-값 조작** | `SET key value`, `GET key`, `DEL key`, `EXISTS key`, `DBSIZE`, `KEYS` |
| **만료 시간 (TTL)** | `EXPIRE key seconds`, `TTL key` |
| **메모리 정책** | `CONFIG SET maxmemory bytes`, `INFO memory` |
| **발행 / 구독** | `SUBSCRIBE channel`, `PUBLISH channel message` |
| **세션 종료** | `exit`, `quit` |

> [!NOTE]
> `SUBSCRIBE`는 CLI 출력 콜백을 등록합니다. 이후 `PUBLISH`가 실행되면 구독 메시지와 전달된 구독자 수가 출력됩니다. 콜백이 없는 모듈 수준 구독은 FIFO 메시지 버퍼를 사용합니다.

---

## 검증 항목

- [x] 해시 충돌, 교체, 삭제와 재해시
- [x] 연결 리스트의 양 끝 연산과 노드 소유권
- [x] 최소 힙 정렬과 빈 힙 예외
- [x] TTL 경계, 오래된 이벤트, 재설정
- [x] UTF-8 메모리 계산과 OOM 원자성
- [x] LRU 승격과 제거 순서
- [x] CLI 명령별 출력과 오류 형식
- [x] 주입한 가짜 시계 및 입출력 함수
- [x] 동적 배열, Stack, Queue, Deque, 이진 트리, BST, Pub/Sub

---

## 확장 설계

현재 범위를 넘어서는 다음 설계는 [`EXTENSION_DESIGN.md`](EXTENSION_DESIGN.md)에 정리되어 있습니다.

- LRU를 LFU로 전환할 때 필요한 빈도 테이블, 버킷 구조, 정책 인터페이스와 빈도 노화
- 100,000개 이상에서 예상되는 해시 충돌, 재해시, TTL, GC, I/O 병목과 프로파일링 지점
- 샤딩, 멀티프로세스 병렬화, 비동기 I/O와 backpressure 적용 방향
- Python 객체와 슬롯 오버헤드를 포함한 실메모리 모델 및 채점 보정 절차

## 설명 및 검증 가이드

프로젝트의 전체 실행 흐름, 발표 순서, 기능별 수동 검증 시나리오와 예상 결과는 [`PROJECT_GUIDE.md`](PROJECT_GUIDE.md)에 정리되어 있습니다.
