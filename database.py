# database.py coordinates database operations
# Connects memory and persistent storage.

import math
import time

from index import Index
from storage import Storage


# When object is created, it initializes an empty index,
# opens or creates its persistent storage file,
# and replays every saved operation.
class Database:
    """Coordinates the in-memory index and persistent log."""

    def __init__(self, filename="data.db"):
        self.index = Index()
        self.expirations = Index()
        self.storage = Storage(filename)

        for operation in self.storage.replay():
            self.apply(operation)

    def apply(self, operation):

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

        # Generate exception for unsupported operations.
        else:
            raise ValueError(f"Unknown log operation: {command}")

    # Set the value for a key.
    # Saves the operation to persistent storage and applies it to the index.
    def set(self, key, value):
        operation = ["SET", key, value]
        self.storage.append([operation])
        self.apply(operation)

    # Retrieve the value if the key has not expired.
    def get(self, key):
        self.check_expiration(key)
        return self.index.get(key)

    # Check whether an unexpired key exists.
    def exists(self, key):
        self.check_expiration(key)
        return self.index.exists(key)

    # Persist a deletion before removing the key from memory.
    def delete(self, key):
        if not self.exists(key):
            return False

        operation = ["DEL", key, None]
        self.storage.append([operation])
        self.apply(operation)

        return True

    # Store multiple key-value pairs in a single batch.
    def mset(self, pairs):
        operations = []

        for key, value in pairs:
            operations.append(["SET", key, value])

        self.storage.append(operations)

        for operation in operations:
            self.apply(operation)

    # Retrieve multiple values in the requested order.
    def mget(self, keys):
        return [self.get(key) for key in keys]

    # Remove expired keys when they are accessed.
    def check_expiration(self, key):
        deadline = self.expirations.get(key)

        if deadline is not None and time.time() >= deadline:
            self.index.delete(key)
            self.expirations.delete(key)

    # Assign an expiration deadline to an existing key.
    def expire(self, key, seconds):
        if not self.exists(key):
            return False

        deadline = time.time() + seconds
        operation = ["EXPIRE", key, deadline]

        self.storage.append([operation])
        self.apply(operation)

        return True

    # Return the remaining lifetime of a key.
    def ttl(self, key):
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
    def range_keys(self, start, end):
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
