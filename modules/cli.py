"""Mini Redis의 대화형 명령줄 인터페이스입니다."""

import re

from .chained_hash_map import ChainedHashMap
from .engine import MemoryLimitError


_INTEGER_PATTERN = re.compile(r"^[+-]?[0-9]+$")


def tokenize(line):
    """큰따옴표 안의 공백을 유지하며 명령줄을 토큰으로 나눕니다.

    큰따옴표는 구분자로만 사용하고 결과에는 포함하지 않습니다.
    빈 따옴표 값은 빈 문자열로 유지합니다.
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

    if in_quotes:
        raise ValueError("unterminated quote")
    if started:
        tokens.append("".join(current))
    return tokens


def parse_integer(text):
    """부호가 있을 수 있는 10진수 정수를 해석합니다."""
    if _INTEGER_PATTERN.match(text) is None:
        raise ValueError("not an integer")
    return int(text)


class CommandProcessor:
    """명령 검증, 저장소 호출, 결과 형식을 담당합니다."""

    __slots__ = ("_store", "_pubsub", "_handlers", "_pending_messages")

    def __init__(self, store, pubsub):
        self._store = store
        self._pubsub = pubsub
        self._pending_messages = []
        self._handlers = ChainedHashMap()
        self._register_handlers()

    def _register_handlers(self):
        self._handlers.put("SET", self._handle_set)
        self._handlers.put("GET", self._handle_get)
        self._handlers.put("DEL", self._handle_delete)
        self._handlers.put("EXISTS", self._handle_exists)
        self._handlers.put("DBSIZE", self._handle_database_size)
        self._handlers.put("KEYS", self._handle_keys)
        self._handlers.put("PUBLISH", self._handle_publish)
        self._handlers.put("SUBSCRIBE", self._handle_subscribe)
        self._handlers.put("CONFIG", self._handle_config)
        self._handlers.put("INFO", self._handle_info)
        self._handlers.put("EXPIRE", self._handle_expire)
        self._handlers.put("TTL", self._handle_ttl)
        self._handlers.put("EXIT", self._handle_exit)
        self._handlers.put("QUIT", self._handle_exit)

    def execute(self, line):
        """명령 한 줄을 실행해 출력 목록과 종료 여부를 반환합니다."""
        try:
            line.encode("utf-8")
        except UnicodeEncodeError:
            return ["(error) ERR invalid UTF-8 input"], False

        try:
            tokens = tokenize(line)
        except ValueError:
            return ["(error) ERR unterminated quote"], False

        if not tokens:
            return [], False

        command = tokens[0].upper()
        handler = self._handlers.get(command)
        if handler is None:
            return ["(error) ERR unknown command '{0}'".format(command)], False
        return handler(tokens[1:])

    @staticmethod
    def _wrong_arguments(command):
        return [
            "(error) ERR wrong number of arguments for '{0}' command".format(command)
        ], False

    def _handle_set(self, args):
        if len(args) != 2:
            return self._wrong_arguments("SET")
        try:
            self._store.set_value(args[0], args[1])
        except MemoryLimitError:
            return ["(error) OOM command not allowed when used_memory > 'maxmemory'"], False
        return ["OK"], False

    def _handle_get(self, args):
        if len(args) != 1:
            return self._wrong_arguments("GET")
        value = self._store.get_value(args[0])
        if value is None:
            return ["(nil)"], False
        return ['"{0}"'.format(value)], False

    def _handle_delete(self, args):
        if len(args) != 1:
            return self._wrong_arguments("DEL")
        return ["(integer) {0}".format(self._store.delete_key(args[0]))], False

    def _handle_exists(self, args):
        if len(args) != 1:
            return self._wrong_arguments("EXISTS")
        exists = 1 if self._store.key_exists(args[0]) else 0
        return ["(integer) {0}".format(exists)], False

    def _handle_database_size(self, args):
        if args:
            return self._wrong_arguments("DBSIZE")
        return ["(integer) {0}".format(self._store.database_size())], False

    def _handle_keys(self, args):
        if args:
            return self._wrong_arguments("KEYS")
        keys = self._store.all_keys()
        if not keys:
            return ["(empty array)"], False
        lines = []
        for index, key in enumerate(keys, 1):
            lines.append('{0}. "{1}"'.format(index, key))
        return lines, False

    def _receive_message(self, channel, message):
        self._pending_messages.append(
            'message "{0}" "{1}"'.format(channel, message)
        )

    def _handle_publish(self, args):
        if len(args) != 2:
            return self._wrong_arguments("PUBLISH")
        delivered = self._pubsub.publish(args[0], args[1])
        lines = self._pending_messages
        self._pending_messages = []
        lines.append("(integer) {0}".format(delivered))
        return lines, False

    def _handle_subscribe(self, args):
        if len(args) != 1:
            return self._wrong_arguments("SUBSCRIBE")
        self._pubsub.subscribe(args[0], self._receive_message)
        return ['Subscribed to channel "{0}"'.format(args[0])], False

    def _handle_config(self, args):
        if len(args) != 3 or args[0].upper() != "SET" or args[1].lower() != "maxmemory":
            return self._wrong_arguments("CONFIG")
        try:
            maximum = parse_integer(args[2])
            if maximum < 0:
                raise ValueError
            self._store.set_max_memory(maximum)
        except ValueError:
            return ["(error) ERR value is not an integer or out of range"], False
        return ["OK"], False

    def _handle_info(self, args):
        if len(args) != 1 or args[0].lower() != "memory":
            return self._wrong_arguments("INFO")
        used, maximum, evicted = self._store.memory_info()
        return [
            "used_memory:{0}".format(used),
            "maxmemory:{0}".format(maximum),
            "evicted_keys:{0}".format(evicted),
        ], False

    def _handle_expire(self, args):
        if len(args) != 2:
            return self._wrong_arguments("EXPIRE")
        try:
            seconds = parse_integer(args[1])
        except ValueError:
            return ["(error) ERR value is not an integer or out of range"], False
        return ["(integer) {0}".format(self._store.expire(args[0], seconds))], False

    def _handle_ttl(self, args):
        if len(args) != 1:
            return self._wrong_arguments("TTL")
        return ["(integer) {0}".format(self._store.remaining_ttl(args[0]))], False

    def _handle_exit(self, args):
        if args:
            return self._wrong_arguments("EXIT")
        return [], True


def run_repl(processor, reader=None, writer=None):
    """입출력을 조정하며 사용자가 종료할 때까지 REPL을 실행합니다."""
    if reader is None:
        reader = input
    if writer is None:
        writer = print

    while True:
        try:
            line = reader("mini-redis> ")
        except EOFError:
            break
        except KeyboardInterrupt:
            writer("")
            break

        output_lines, should_exit = processor.execute(line)
        for output_line in output_lines:
            writer(output_line)
        if should_exit:
            break


__all__ = ["CommandProcessor", "tokenize", "parse_integer", "run_repl"]
