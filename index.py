# index.py organizes and searches data in memory.
# Implements in memory data structure instead of Python's built in dictionary.

from typing import Any

type Value = str | float | list[Any]


class Index:
    """Custom linear-search index backed by a list of key-value pairs."""

    def __init__(self) -> None:
        """Initialize an empty list of key-value pairs."""
        self.entries: list[tuple[str, Value]] = []

    def find(self, key: str) -> int:
        """Return the position of a key, or -1 if it is not present."""

        # enumerate provides both position and contents of each list element.
        for position, (stored_key, _) in enumerate(self.entries):
            if stored_key == key:
                return position

        return -1

    # Set the value for a key.
    # If the key already exists, update the value.
    def set(self, key: str, value: Value) -> None:
        """Insert a new pair or replace the value of an existing key."""
        position = self.find(key)

        if position == -1:
            self.entries.append((key, value))

        else:
            self.entries[position] = (key, value)

    # Retrieve the value for a key.
    def get(self, key: str) -> Value | None:
        """Return the stored value, or None if the key is missing."""
        position = self.find(key)

        if position == -1:
            return None

        return self.entries[position][1]

    # Check whether a key exists in memory.
    def exists(self, key: str) -> bool:
        """Return True if the key is present in the index."""

        return self.find(key) != -1

    # Remove a key-value pair from memory.
    def delete(self, key: str) -> bool:
        """Remove a key-value pair and report whether it was found."""
        position = self.find(key)

        if position == -1:
            return False

        self.entries.pop(position)

        return True

    # Return all keys stored in the index.
    def keys(self) -> list[str]:
        """Return a list of all keys in their current storage order."""

        return [key for key, _ in self.entries]

    # Remove all entries from the index.
    def clear(self) -> None:
        """Remove every key-value pair from the index."""
        self.entries.clear()
