import io
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from modules.cli import CommandProcessor, run_repl, tokenize
from modules.engine import MiniRedis
from modules.pubsub import PubSubManager


class CliTests(unittest.TestCase):
    def make_processor(self):
        return CommandProcessor(MiniRedis(), PubSubManager())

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
                run_repl(self.make_processor())
        text = output.getvalue()
        self.assertIn("OK", text)
        self.assertIn('"Alice"', text)
        self.assertIn("(integer) 1", text)
        self.assertIn("(integer) 0", text)
        self.assertIn("(nil)", text)

    def test_unknown_cmd(self):
        with patch("builtins.input", side_effect=["HELLO", "QUIT"]):
            with redirect_stdout(io.StringIO()) as output:
                run_repl(self.make_processor())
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
                run_repl(self.make_processor())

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
                'message "news" "hello world"',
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
                run_repl(self.make_processor())

        self.assertEqual(
            [
                "OK",
                "OK",
                "(error) OOM command not allowed when used_memory > 'maxmemory'",
            ],
            output.getvalue().splitlines(),
        )

    def test_command_processor_can_run_without_console_io(self):
        processor = self.make_processor()
        self.assertEqual((["OK"], False), processor.execute("set key value"))
        self.assertEqual((['"value"'], False), processor.execute("get key"))
        self.assertEqual(([], True), processor.execute("QUIT"))

    def test_unterminated_quote_returns_error(self):
        processor = self.make_processor()
        self.assertEqual(
            (["(error) ERR unterminated quote"], False),
            processor.execute('SET key "value'),
        )

    def test_invalid_utf8_input_returns_error(self):
        processor = self.make_processor()
        self.assertEqual(
            (["(error) ERR invalid UTF-8 input"], False),
            processor.execute("\udcff\udcfeSET name 1"),
        )

    def test_repl_accepts_injected_io(self):
        commands = iter(["SET key value", "GET key", "QUIT"])
        output = []
        run_repl(
            self.make_processor(),
            reader=lambda prompt: next(commands),
            writer=output.append,
        )
        self.assertEqual(["OK", '"value"'], output)

    def test_repl_exits_cleanly_on_keyboard_interrupt(self):
        output = []

        def interrupt_reader(prompt):
            raise KeyboardInterrupt

        run_repl(
            self.make_processor(),
            reader=interrupt_reader,
            writer=output.append,
        )
        self.assertEqual([""], output)


if __name__ == "__main__":
    unittest.main()
