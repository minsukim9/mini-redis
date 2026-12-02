# Mini Redis

Python 표준 라이브러리만 사용해 해시맵, 이중 연결 리스트, 최소 힙을 직접 구현한 CLI 기반 인메모리 저장소입니다.

## 실행

Python 3.8 이상이 필요합니다.

```bash
python3 mini_redis.py
```

지원 명령은 다음과 같습니다.

- `SET key value`, `GET key`, `DEL key`, `EXISTS key`
- `DBSIZE`, `KEYS`
- `EXPIRE key seconds`, `TTL key`
- `CONFIG SET maxmemory bytes`, `INFO memory`
- `PUBLISH channel message`, `SUBSCRIBE channel`
- `exit`, `quit`

공백이 포함된 키나 값은 큰따옴표로 감쌀 수 있습니다.

```text
mini-redis> SET user:1 "hello world"
OK
mini-redis> GET user:1
"hello world"
```

## 테스트

```bash
python3 -m unittest discover -s tests -v
```

보너스 과제로 동적 배열, Stack/Queue/Deque, 이진 트리 순회, BST, Pub/Sub를 구현했습니다. 상세 설계는 `docs/MINI_REDIS_HANDOFF.md`, 자료구조 비교는 `docs/STACK_QUEUE_DEQUE.md`를 참고하세요.

## 설계

- `MiniRedis`: 저장소, TTL, LRU와 메모리 정책 조정
- `CommandProcessor`: 명령 검증, 실행과 결과 형식 생성
- `run_repl`: 입력과 출력 흐름 제어
- `mini_redis.py`: 의존 객체 생성과 조립

구현 모듈은 `modules/`, 상세 문서는 `docs/`, 테스트는 `tests/`에 구분해 배치했습니다.

시스템 시간, 저장소, Pub/Sub, 입출력을 외부에서 주입할 수 있어 핵심 로직을 콘솔이나 실제 시간과 분리해 테스트할 수 있습니다.
