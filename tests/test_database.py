# Automated tests for database functionality and persistence.

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from database import Database


class TestDatabase(unittest.TestCase):
    # Create an isolated database before each test.
    def setUp(self) -> None:
        self.directory = tempfile.TemporaryDirectory()
        self.filename = Path(self.directory.name) / "test.db"
        self.database = Database(self.filename)

    # Remove temporary test files after each test.
    def tearDown(self) -> None:
        self.directory.cleanup()

    # Test basic insertion and retrieval.
    def test_set_get(self) -> None:
        self.database.set("pet", "dog")
        self.assertEqual(self.database.get("pet"), "dog")

        self.database.set("pet", "cat")
        self.assertEqual(self.database.get("pet"), "cat")

        self.assertIsNone(self.database.get("missing"))

    # Test key deletion and existence.
    def test_delete_exists(self) -> None:
        self.database.set("pet", "dog")

        self.assertTrue(self.database.exists("pet"))
        self.assertTrue(self.database.delete("pet"))
        self.assertFalse(self.database.exists("pet"))
        self.assertFalse(self.database.delete("pet"))

    # Test batch operations.
    def test_mset_mget(self):
        self.database.mset([("a", "one"), ("b", "two")])

        self.assertEqual(
            self.database.mget(["b", "a", "missing"]),
            ["two", "one", None],
        )

    # Test expiration without waiting in real time.
    def test_expiration(self):
        with patch("database.time.time", return_value=1000):
            self.database.set("pet", "dog")
            self.assertEqual(self.database.ttl("pet"), -1)
            self.assertTrue(self.database.expire("pet", 10))
            self.assertEqual(self.database.ttl("pet"), 10)

        with patch("database.time.time", return_value=1011):
            self.assertIsNone(self.database.get("pet"))
            self.assertEqual(self.database.ttl("pet"), -2)

    # Test inclusive and unbounded range queries.
    def test_range(self):
        self.database.mset(
            [
                ("c", "three"),
                ("a", "one"),
                ("b", "two"),
            ]
        )

        self.assertEqual(
            self.database.range_keys("a", "b"),
            ["a", "b"],
        )
        self.assertEqual(
            self.database.range_keys("", ""),
            ["a", "b", "c"],
        )

    # Test persistent recovery.
    def test_persistence(self):
        self.database.set("pet", "dog")

        recovered = Database(self.filename)

        self.assertEqual(recovered.get("pet"), "dog")

    # Test transaction rollback.
    def test_abort(self):
        self.database.set("pet", "dog")
        self.assertTrue(self.database.begin())

        self.database.set("pet", "cat")
        self.assertEqual(self.database.get("pet"), "cat")

        self.assertTrue(self.database.abort())
        self.assertEqual(self.database.get("pet"), "dog")

    # Test durable transaction commits.
    def test_commit(self):
        self.assertTrue(self.database.begin())
        self.database.set("pet", "dog")
        self.assertTrue(self.database.commit())

        recovered = Database(self.filename)

        self.assertEqual(recovered.get("pet"), "dog")

    # Test uncommitted changes are not persisted.
    def test_uncommitted_recovery(self):
        self.database.begin()
        self.database.set("pet", "dog")

        recovered = Database(self.filename)

        self.assertIsNone(recovered.get("pet"))

    # Test hash operations.
    def test_hashes(self):

        self.assertEqual(self.database.hset("student", "school", "UNT"), 1)

        self.assertEqual(self.database.hset("student", "major", "CS"), 1)

        self.assertEqual(self.database.hget("student", "school"), "UNT")

        self.assertEqual(
            self.database.hgetall("student"),
            [("school", "UNT"), ("major", "CS")],
        )

    # Test list operations.
    def test_lists(self):
        self.assertEqual(self.database.lpush("queue", ["dog"]), 1)
        self.assertEqual(self.database.rpush("queue", ["cat"]), 2)
        self.assertEqual(self.database.lpush("queue", ["bird"]), 3)

        self.assertEqual(
            self.database.lrange("queue", 0, -1),
            ["bird", "dog", "cat"],
        )

        self.assertEqual(self.database.lpop("queue"), "bird")

    # Test integer counters.
    def test_counters(self):
        self.assertEqual(self.database.incr("counter"), 1)
        self.assertEqual(self.database.incr("counter"), 2)
        self.assertEqual(self.database.decr("counter"), 1)

        self.database.set("invalid", "dog")

        with self.assertRaises(ValueError):
            self.database.incr("invalid")

    # Test permanent database clearing.
    def test_flushdb(self):

        self.database.set("pet", "dog")
        self.database.hset("student", "school", "UNT")
        self.database.lpush("queue", ["cat"])
        self.database.expire("pet", 60)

        self.database.flushdb()

        self.assertEqual(self.database.range_keys("", ""), [])
        self.assertEqual(self.database.ttl("pet"), -2)

        recovered = Database(self.filename)

        self.assertEqual(recovered.range_keys("", ""), [])

    # Verify deleted keys do not reappear after restarting.
    def test_persistent_deletion(self):
        self.database.set("pet", "dog")
        self.database.delete("pet")

        recovered = Database(self.filename)

        self.assertIsNone(recovered.get("pet"))

    # Verify expiration continues across restarts.
    def test_persistent_expiration(self):
        with patch("database.time.time", return_value=1000):
            self.database.set("pet", "dog")
            self.database.expire("pet", 10)

        with patch("database.time.time", return_value=1011):
            recovered = Database(self.filename)

            self.assertFalse(recovered.exists("pet"))
            self.assertEqual(recovered.ttl("pet"), -2)

    # Verify incomplete log records are discarded after a crash.
    def test_incomplete_log_recovery(self):
        self.database.set("pet", "dog")
        original_size = self.filename.stat().st_size

        with self.filename.open("ab") as file:
            file.write(b'[["SET", "incomplete", "value"')

        recovered = Database(self.filename)

        self.assertEqual(recovered.get("pet"), "dog")
        self.assertIsNone(recovered.get("incomplete"))
        self.assertEqual(self.filename.stat().st_size, original_size)

    # Verify rollback preserves hashes and lists.
    def test_collection_rollback(self):
        self.database.hset("student", "school", "UNT")
        self.database.rpush("queue", ["dog", "cat"])

        self.database.begin()
        self.database.hset("student", "school", "TAMU")
        self.database.lpop("queue")
        self.database.abort()

        self.assertEqual(self.database.hget("student", "school"), "UNT")

        self.assertEqual(
            self.database.lrange("queue", 0, -1),
            ["dog", "cat"],
        )

    # Verify FLUSHDB can be rolled back.
    def test_flushdb_rollback(self):
        self.database.set("pet", "dog")

        self.database.begin()
        self.database.flushdb()

        self.assertFalse(self.database.exists("pet"))

        self.database.abort()

        self.assertEqual(self.database.get("pet"), "dog")


if __name__ == "__main__":
    unittest.main()
