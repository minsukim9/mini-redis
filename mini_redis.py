"""Mini Redis 명령줄 인터페이스의 실행 진입점입니다."""

from modules.cli import CommandProcessor, run_repl
from modules.engine import MiniRedis
from modules.pubsub import PubSubManager


def main():
    processor = CommandProcessor(MiniRedis(), PubSubManager())
    run_repl(processor)


if __name__ == "__main__":
    main()
