"""Mini Redis 명령줄 인터페이스의 실행 진입점입니다."""

from cli import CommandProcessor, run_repl
from engine import MiniRedis
from pubsub import PubSubManager


def main():
    processor = CommandProcessor(MiniRedis(), PubSubManager())
    run_repl(processor)


if __name__ == "__main__":
    main()
