# database.py coordinates database operations
# Connects memory and persistent storage.

import math
import time
from pathlib import Path
from typing import Any

from index import Index, Value
from storage import Operation, Storage


# When object is created, it initializes an empty index,
# opens or creates its persistent storage file,
# and replays every saved operation.
class Database:
    """Coordinates the in-memory index and persistent log."""

    def __init__(self, filename: str | Path = "data.db") -> None:
        """Initialize indexes and transaction state, then replay the log."""
        self.index = Index()
        self.expirations = Index()
        self.storage = Storage(filename)

        # Transaction state.
        self.pending_operations = None
        self.snapshot = None

        for operation in self.storage.replay():
            self.apply(operation)

    def apply(self, operation: Operation) -> None:
        """Apply a logged operation to memory without writing it to disk.
        SET replaces the value and clears its expiration. DEL and FLUSHDB
        remove associated expiration records. Unknown commands raise ValueError.
        """

        # Unpack the operation into its components.
        command, key, value = operation

        if command == "SET":
            self.index.set(key, value)

            self.expirations.delete(key)

        elif command == "DEL":
            self.index.delete(key)
            self.expirations.delete(key)

        elif command == "EXPIRE":
            self.expirations.set(key, value)

        elif command == "FLUSHDB":
            self.index.clear()
            self.expirations.clear()

        # Generate exception for unsupported operations.
        else:
            raise ValueError(f"Unknown log operation: {command}")

    # Persist immediately unless a transaction is active.

    def write(self, operations: list[Operation]) -> None:
        """Persist operations or buffer them during an active transaction.
        Apply each operation to the active indexes so reads can see pending writes.
        """

        if self.pending_operations is None:
            self.storage.append(operations)

        else:
            self.pending_operations.extend(operations)

        for operation in operations:
            self.apply(operation)

    # Retrieve a collection and validate its data type.
    def get_collection(self, key: str, collection_type: str) -> list[Any]:
        """Return the items of a collection with the requested type.
        Return an empty list for missing or expired keys. Raise ValueError
        when an existing value has an incompatible data type.
        """
        value = self.get(key)

        if value is None:
            return []

        if not isinstance(value, list) or value[0] != collection_type:
            raise ValueError("wrong data type")

        return value[1]

    # Save a collection while preserving its expiration deadline.
    def write_collection(
        self, key: str, collection_type: str, items: list[Any]
    ) -> None:
        """Save a typed collection while preserving its expiration deadline.
        Store the value and its existing deadline in the same operation batch.
        """
        deadline = self.expirations.get(key)

        operations = [["SET", key, [collection_type, items]]]

        if deadline is not None:
            operations.append(["EXPIRE", key, deadline])

        self.write(operations)

    # Set the value for a key.
    # Saves the operation to persistent storage and applies it to the index.
    def set(self, key: str, value: str) -> None:
        """Store or replace a string value, clearing any previous expiration."""
        operation = ["SET", key, value]
        self.write([operation])

    # Retrieve the value if the key has not expired.
    def get(self, key: str) -> Value | None:
        """Return the unexpired value, or None if the key is missing."""
        self.check_expiration(key)

        return self.index.get(key)

    # Check whether an unexpired key exists.
    def exists(self, key: str) -> bool:
        """Return True if the key exists and has not expired."""
        self.check_expiration(key)

        return self.index.exists(key)

    # Remove an existing key.
    def delete(self, key: str) -> bool:
        """Remove a key and return True, or False if it is missing or expired."""

        if not self.exists(key):
            return False

        operation = ["DEL", key, None]
        self.write([operation])

        return True

    # Store multiple key-value pairs in a single batch.
    def mset(self, pairs: list[tuple[str, str]]) -> None:
        """Store multiple key-value pairs in a single operation batch."""
        operations = []

        for key, value in pairs:
            operations.append(["SET", key, value])

        self.write(operations)

    # Retrieve multiple values in the requested order.
    def mget(self, keys: list[str]) -> list[Value | None]:
        """Return values in the requested key order, using None for missing keys."""
        return [self.get(key) for key in keys]

    # Remove expired keys when they are accessed.
    def check_expiration(self, key: str) -> None:
        """Remove an expired key and its deadline from the in-memory indexes.
        The persisted absolute deadline makes an additional log write unnecessary.
        """
        deadline = self.expirations.get(key)

        if deadline is not None and time.time() >= deadline:
            self.index.delete(key)
            self.expirations.delete(key)

    # Assign an expiration deadline to an existing key.
    def expire(self, key: str, seconds: int) -> bool:
        """Set an absolute expiration deadline in seconds from the current time.
        Return False for missing or expired keys and True on success.
        Nonpositive durations make an existing key immediately expired.
        """

        if not self.exists(key):
            return False

        deadline = time.time() + seconds
        operation = ["EXPIRE", key, deadline]

        self.write([operation])

        return True

    # Return the remaining lifetime of a key.
    def ttl(self, key: str) -> int:
        """Return the remaining lifetime of a key in whole seconds, rounded up.
        Return -1 for a key without an expiration deadline and -2 for a
        missing or expired key.
        """

        if not self.exists(key):
            return -2

        deadline = self.expirations.get(key)

        if deadline is None:
            return -1

        remaining = deadline - time.time()

        if remaining <= 0:
            self.check_expiration(key)
            return -2

        return math.ceil(remaining)

    # Retrieve unexpired keys within an inclusive range.
    def range_keys(self, start: str, end: str) -> list[str]:
        """Return sorted, unexpired keys within inclusive lexicographical bounds.
        An empty start or end string represents an unbounded endpoint.
        """
        results = []

        for key in self.index.keys():
            if not self.exists(key):
                continue

            if start != "" and key < start:
                continue

            if end != "" and key > end:
                continue

            results.append(key)

        return sorted(results)

    # Start a transaction and preserve the original state.
    def begin(self) -> bool:
        """Start a transaction by copying both indexes and initializing a buffer.
        Return False if a transaction is already active; otherwise return True.
        """

        if self.pending_operations is not None:
            return False

        self.snapshot = (
            self.index.entries.copy(),
            self.expirations.entries.copy(),
        )

        self.pending_operations = []

        return True

    # Permanently save all pending transaction operations.
    def commit(self) -> bool:
        """Persist buffered operations as one batch and end the transaction.
        Return False if no transaction is active; otherwise return True.
        """

        if self.pending_operations is None:
            return False

        if self.pending_operations:
            self.storage.append(self.pending_operations)

        self.pending_operations = None
        self.snapshot = None

        return True

    # Restore the database state from before the transaction.
    def abort(self) -> bool:
        """Restore the original indexes and discard all uncommitted operations.
        Return False if no transaction is active; otherwise return True.
        """

        if self.pending_operations is None:
            return False

        self.index.entries = self.snapshot[0]
        self.expirations.entries = self.snapshot[1]

        self.pending_operations = None
        self.snapshot = None

        return True

    # Create or update a field within a hash.
    def hset(self, key: str, field: str, value: str) -> int:
        """Insert or replace a hash field using copy-on-write.
        Return 1 for a new field or 0 for an updated field. Raise ValueError
        if the key contains a different data type.
        """
        fields = self.get_collection(key, "hash").copy()

        for position, (stored_field, _) in enumerate(fields):
            if stored_field == field:
                fields[position] = [field, value]
                self.write_collection(key, "hash", fields)

                return 0

        fields.append([field, value])
        self.write_collection(key, "hash", fields)

        return 1

    # Retrieve a specific field from a hash.
    def hget(self, key: str, field: str) -> str | None:
        """Return a hash field value, or None if the key or field is missing.
        Raise ValueError if the key contains a different data type.
        """
        fields = self.get_collection(key, "hash")

        for stored_field, value in fields:
            if stored_field == field:
                return value

        return None

    # Retrieve every field-value pair from a hash.
    def hgetall(self, key: str) -> list[tuple[str, str]]:
        """Return all hash field-value pairs in their stored order.
        Return an empty list for a missing key and raise ValueError
        if the key contains a different data type.
        """
        fields = self.get_collection(key, "hash")

        return [(field, value) for field, value in fields]

    # Insert values at the beginning of a list.
    def lpush(self, key: str, values: list[str]) -> int:
        """Prepend values and return the updated list length.
        Each value is inserted at index zero, reversing the new values.
        Copy-on-write preserves the original list for transaction rollback.
        """
        items = self.get_collection(key, "list").copy()

        for value in values:
            items.insert(0, value)

        self.write_collection(key, "list", items)

        return len(items)

    # Append values to the end of a list.
    def rpush(self, key: str, values: list[str]) -> int:
        """Append values in argument order and return the updated list length.
        Copy-on-write preserves the original list for transaction rollback.
        """
        items = self.get_collection(key, "list").copy()

        items.extend(values)
        self.write_collection(key, "list", items)

        return len(items)

    # Retrieve items within an inclusive index range.
    def lrange(self, key: str, start: int, end: int) -> list[str]:
        """Return list items within inclusive index boundaries.
        Negative indexes count from the end. Bounds are adjusted to
        the list length, and an empty or reversed range returns an empty list.
        """
        items = self.get_collection(key, "list")
        length = len(items)

        # Convert negative indexes.
        if start < 0:
            start += length

        if end < 0:
            end += length

        # Restrict indexes to valid boundaries.
        start = max(0, start)
        end = min(length - 1, end)

        if start > end:
            return []

        return items[start : end + 1]

    # Remove and return the first item in a list.
    def lpop(self, key: str) -> str | None:
        """Remove and return the first list item, or None if no item exists.
        Delete the key if its last item is removed.
        """
        items = self.get_collection(key, "list").copy()

        if not items:
            return None

        value = items.pop(0)

        if items:
            self.write_collection(key, "list", items)

        else:
            self.delete(key)

        return value

    # Change an integer value by the specified amount.
    def change_counter(self, key: str, amount: int) -> int:
        """Adjust a string-encoded integer and return the resulting number.
        Missing keys start at zero. Preserve existing expiration deadlines
        and raise ValueError for incompatible or noninteger values.
        """
        value = self.get(key)

        if value is None:
            number = 0

        elif isinstance(value, str):
            number = int(value)

        else:
            raise ValueError("wrong data type")

        number += amount

        # Preserve the existing expiration deadline.
        deadline = self.expirations.get(key)
        operations = [["SET", key, str(number)]]

        if deadline is not None:
            operations.append(["EXPIRE", key, deadline])

        self.write(operations)

        return number

    # Increase a counter by one.
    def incr(self, key: str) -> int:
        """Increment an integer counter by one and return the new value."""

        return self.change_counter(key, 1)

    # Decrease a counter by one.
    def decr(self, key: str) -> int:
        """Decrement an integer counter by one and return the new value."""

        return self.change_counter(key, -1)

    # Remove all keys and expiration records.
    def flushdb(self) -> None:
        """Clear both indexes through a persistent, transaction-aware operation."""
        operation = ["FLUSHDB", None, None]
        self.write([operation])
