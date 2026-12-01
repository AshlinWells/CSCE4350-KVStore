# index.py organizes and searches data in memory.
# Implements in memory data structure instead of Python's built in dictionary.

from typing import Any

type Value = str | float | list[Any]


class Index:
    """Custom linear-search index backed by a list of key-value pairs."""

    def __init__(self) -> None:
        self.entries: list[tuple[str, Value]] = []

    def find(self, key: str) -> int:

        # enumerate provides both position and contents of each list element.
        for position, (stored_key, _) in enumerate(self.entries):
            if stored_key == key:
                return position

        return -1

    # Set the value for a key.
    # If the key already exists, update the value.
    def set(self, key: str, value: Value) -> None:
        position = self.find(key)

        if position == -1:
            self.entries.append((key, value))

        else:
            self.entries[position] = (key, value)

    # Retrieve the value for a key.
    def get(self, key: str) -> Value | None:
        position = self.find(key)

        if position == -1:
            return None

        return self.entries[position][1]

    # Check whether a key exists in memory.
    def exists(self, key: str) -> bool:

        return self.find(key) != -1

    # Remove a key-value pair from memory.
    def delete(self, key: str) -> bool:
        position = self.find(key)

        if position == -1:
            return False

        self.entries.pop(position)

        return True

    # Return all keys stored in the index.
    def keys(self) -> list[str]:

        return [key for key, _ in self.entries]

    # Remove all entries from the index.
    def clear(self) -> None:
        self.entries.clear()
