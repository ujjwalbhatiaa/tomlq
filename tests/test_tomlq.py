"""Tests for tomlq. Run: python3 -m pytest tests/  (or python3 tests/test_tomlq.py)"""

import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
import tomlq

SAMPLE = '''
title = "demo"
version = 3
ratio = 0.75
enabled = true
released = 2026-12-15

[owner]
name = "Ujjwal Bhatia"
email = "owner@example.com"

[database]
host = "localhost"
ports = [8000, 8001]

[[servers]]
host = "alpha"
role = "web"

[[servers]]
host = "beta"
role = "db"

["a.b"]
c = 42
'''


class TomlqTest(unittest.TestCase):
    def setUp(self):
        fd, self.path = tempfile.mkstemp(suffix=".toml")
        with os.fdopen(fd, "w") as fh:
            fh.write(SAMPLE)
        self.data = tomlq.load(self.path)

    def tearDown(self):
        os.unlink(self.path)

    def test_get_scalar(self):
        self.assertEqual(tomlq.resolve(self.data, "title"), "demo")
        self.assertEqual(tomlq.resolve(self.data, "version"), 3)
        self.assertEqual(tomlq.resolve(self.data, "enabled"), True)

    def test_get_nested_table(self):
        self.assertEqual(tomlq.resolve(self.data, "owner.name"), "Ujjwal Bhatia")
        self.assertEqual(tomlq.resolve(self.data, "database.host"), "localhost")

    def test_get_array_index(self):
        self.assertEqual(tomlq.resolve(self.data, "servers.0.host"), "alpha")
        self.assertEqual(tomlq.resolve(self.data, "servers.1.role"), "db")
        self.assertEqual(tomlq.resolve(self.data, "database.ports.1"), 8001)
        self.assertEqual(tomlq.resolve(self.data, "servers.-1.host"), "beta")

    def test_get_quoted_key_with_dot(self):
        self.assertEqual(tomlq.resolve(self.data, '"a.b".c'), 42)

    def test_missing_path_raises(self):
        with self.assertRaises(KeyError):
            tomlq.resolve(self.data, "owner.phone")
        with self.assertRaises(KeyError):
            tomlq.resolve(self.data, "servers.9.host")
        with self.assertRaises(KeyError):
            tomlq.resolve(self.data, "title.length")

    def test_split_path(self):
        self.assertEqual(tomlq.split_path("a.b.c"), ["a", "b", "c"])
        self.assertEqual(tomlq.split_path('"a.b".c'), ["a.b", "c"])
        self.assertEqual(tomlq.split_path(""), [])

    def test_render(self):
        self.assertEqual(tomlq.render(True), "true")
        self.assertEqual(tomlq.render(False), "false")
        self.assertEqual(tomlq.render(self.data["released"]), "2026-12-15")
        self.assertEqual(json.loads(tomlq.render({"x": 1})), {"x": 1})

    def test_flatten(self):
        flat = dict(tomlq.flatten(self.data))
        self.assertEqual(flat["owner.name"], "Ujjwal Bhatia")
        self.assertEqual(flat["servers.0.host"], "alpha")
        self.assertEqual(flat["database.ports"], [8000, 8001])
        self.assertEqual(flat["a.b.c"], 42)

    def test_main_get_and_check(self):
        self.assertEqual(tomlq.main(["check", self.path]), 0)
        self.assertEqual(tomlq.main(["get", self.path, "owner.name"]), 0)
        self.assertEqual(tomlq.main(["get", self.path, "nope"]), 1)
        self.assertEqual(tomlq.main(["keys", self.path]), 0)
        self.assertEqual(tomlq.main(["keys", self.path, "servers"]), 0)
        self.assertEqual(tomlq.main(["to-json", self.path]), 0)
        self.assertEqual(tomlq.main(["flatten", self.path]), 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
