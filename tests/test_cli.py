import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from cli import run_repl, tokenize
from engine import MiniRedis


class CliTests(unittest.TestCase):
    def test_quoted_values_are_single_tokens(self):
        self.assertEqual(
            ["SET", "user:1", "hello world"],
            tokenize('SET user:1 "hello world"'),
        )
        self.assertEqual(["SET", "key", ""], tokenize('SET key ""'))
        self.assertEqual(
            ["SET", "some key", "value"],
            tokenize('SET "some key" "value"'),
        )

    def test_repl_basic_flow(self):
        lines = [
            "SET user:1 Alice",
            "GET user:1",
            "EXISTS user:1",
            "DEL user:1",
            "EXISTS user:1",
            "GET user:1",
            "QUIT",
        ]
        output = io.StringIO()
        with patch("builtins.input", side_effect=lines):
            with redirect_stdout(output):
                run_repl(MiniRedis())
        text = output.getvalue()
        self.assertIn("OK", text)
        self.assertIn('"Alice"', text)
        self.assertIn("(integer) 1", text)
        self.assertIn("(integer) 0", text)
        self.assertIn("(nil)", text)

    def test_unknown_cmd(self):
        with patch("builtins.input", side_effect=["HELLO", "QUIT"]):
            with redirect_stdout(io.StringIO()) as output:
                run_repl(MiniRedis())
        self.assertIn("(error) ERR unknown command 'HELLO'", output.getvalue())

    def test_repl_ttl_memory_and_pubsub_flow(self):
        lines = [
            "SET key value",
            "DBSIZE",
            "KEYS",
            "EXPIRE key 10",
            "TTL key",
            "CONFIG SET maxmemory 100",
            "INFO memory",
            "SUBSCRIBE news",
            'PUBLISH news "hello world"',
            "QUIT",
        ]
        output = io.StringIO()
        with patch("builtins.input", side_effect=lines):
            with redirect_stdout(output):
                run_repl(MiniRedis())

        self.assertEqual(
            [
                "OK",
                "(integer) 1",
                '1. "key"',
                "(integer) 1",
                "(integer) 10",
                "OK",
                "used_memory:8",
                "maxmemory:100",
                "evicted_keys:0",
                'Subscribed to channel "news"',
                "(integer) 1",
            ],
            output.getvalue().splitlines(),
        )

    def test_repl_prints_exact_oom_error(self):
        lines = [
            "CONFIG SET maxmemory 4",
            "SET a x",
            "SET key value",
            "QUIT",
        ]
        output = io.StringIO()
        with patch("builtins.input", side_effect=lines):
            with redirect_stdout(output):
                run_repl(MiniRedis())

        self.assertEqual(
            [
                "OK",
                "OK",
                "(error) OOM command not allowed when used_memory > 'maxmemory'",
            ],
            output.getvalue().splitlines(),
        )


if __name__ == "__main__":
    unittest.main()
