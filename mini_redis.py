"""Entry point for the Mini Redis command-line interface."""

from cli import run_repl
from engine import MiniRedis


def main():
    run_repl(MiniRedis())


if __name__ == "__main__":
    main()
