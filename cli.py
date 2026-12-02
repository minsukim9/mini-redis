"""Interactive command-line interface for Mini Redis."""

import re

from engine import MemoryLimitError, MiniRedis
from pubsub import PubSubManager


_INTEGER_PATTERN = re.compile(r"^[+-]?[0-9]+$")


def tokenize(line):
    """Split a command line, honoring double-quoted whitespace.

    Quotes are delimiters and are not retained in the resulting token.
    Empty quoted values remain as empty strings.
    """
    tokens = []
    current = []
    in_quotes = False
    started = False

    for char in line:
        if char == '"':
            in_quotes = not in_quotes
            started = True
        elif char.isspace() and not in_quotes:
            if current or started:
                tokens.append("".join(current))
                current = []
                started = False
        else:
            current.append(char)
            started = True

    if started:
        tokens.append("".join(current))
    return tokens


def parse_integer(text):
    """Parse an optional-sign decimal integer or raise ValueError."""
    if _INTEGER_PATTERN.match(text) is None:
        raise ValueError("not an integer")
    return int(text)


def _print_error(message):
    print("(error) " + message)


def _print_keys(keys):
    if not keys:
        print("(empty array)")
        return
    for index, key in enumerate(keys, 1):
        print('{0}. "{1}"'.format(index, key))


def run_repl(store, pubsub=None):
    """Read and execute commands until the user asks to exit."""
    if pubsub is None:
        pubsub = PubSubManager()
    while True:
        try:
            line = input("mini-redis> ")
        except EOFError:
            break

        line = line.strip()
        if not line:
            continue

        tokens = tokenize(line)
        if not tokens:
            continue

        command = tokens[0].upper()
        args = tokens[1:]

        if command in ("EXIT", "QUIT"):
            break

        if command == "SET":
            if len(args) != 2:
                _print_error("ERR wrong number of arguments for 'SET' command")
                continue
            try:
                store.set_value(args[0], args[1])
                print("OK")
            except MemoryLimitError:
                print("(error) OOM command not allowed when used_memory > 'maxmemory'")

        elif command == "GET":
            if len(args) != 1:
                _print_error("ERR wrong number of arguments for 'GET' command")
                continue
            value = store.get_value(args[0])
            if value is None:
                print("(nil)")
            else:
                print('"{0}"'.format(value))

        elif command == "DEL":
            if len(args) != 1:
                _print_error("ERR wrong number of arguments for 'DEL' command")
                continue
            print("(integer) {0}".format(store.delete_key(args[0])))

        elif command == "EXISTS":
            if len(args) != 1:
                _print_error("ERR wrong number of arguments for 'EXISTS' command")
                continue
            print("(integer) {0}".format(1 if store.key_exists(args[0]) else 0))

        elif command == "DBSIZE":
            if args:
                _print_error("ERR wrong number of arguments for 'DBSIZE' command")
                continue
            print("(integer) {0}".format(store.database_size()))

        elif command == "KEYS":
            if args:
                _print_error("ERR wrong number of arguments for 'KEYS' command")
                continue
            _print_keys(store.all_keys())

        elif command == "PUBLISH":
            if len(args) != 2:
                _print_error("ERR wrong number of arguments for 'PUBLISH' command")
                continue
            print("(integer) {0}".format(pubsub.publish(args[0], args[1])))

        elif command == "SUBSCRIBE":
            if len(args) != 1:
                _print_error("ERR wrong number of arguments for 'SUBSCRIBE' command")
                continue
            pubsub.subscribe(args[0])
            print('Subscribed to channel "{0}"'.format(args[0]))

        elif command == "CONFIG":
            if len(args) != 3 or args[0].upper() != "SET" or args[1].lower() != "maxmemory":
                _print_error("ERR wrong number of arguments for 'CONFIG' command")
                continue
            try:
                maximum = parse_integer(args[2])
                if maximum < 0:
                    raise ValueError
                store.set_max_memory(maximum)
            except ValueError:
                _print_error("ERR value is not an integer or out of range")
                continue
            print("OK")

        elif command == "INFO":
            if len(args) != 1 or args[0].lower() != "memory":
                _print_error("ERR wrong number of arguments for 'INFO' command")
                continue
            used, maximum, evicted = store.memory_info()
            print("used_memory:{0}".format(used))
            print("maxmemory:{0}".format(maximum))
            print("evicted_keys:{0}".format(evicted))

        elif command == "EXPIRE":
            if len(args) != 2:
                _print_error("ERR wrong number of arguments for 'EXPIRE' command")
                continue
            try:
                seconds = parse_integer(args[1])
            except ValueError:
                _print_error("ERR value is not an integer or out of range")
                continue
            print("(integer) {0}".format(store.expire(args[0], seconds)))

        elif command == "TTL":
            if len(args) != 1:
                _print_error("ERR wrong number of arguments for 'TTL' command")
                continue
            print("(integer) {0}".format(store.remaining_ttl(args[0])))

        else:
            _print_error("ERR unknown command '{0}'".format(command))


__all__ = ["tokenize", "parse_integer", "run_repl"]
