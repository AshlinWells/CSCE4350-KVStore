# index.py organizes and searches data in memory.
# Implements in memory data strcuture instead of Python's built in dictionary.


class Index:
    """Custom linear-search index backend by a list of key-value pairs."""

    def __init__(self):
        self.entries = []

    def find(self, key):

        # enumerate provides both position and contents of each list element.
        for postion, (stored_key, _) in enumerate(self.entries):
            if stored_key == key:
                return postion

        return -1

    # Set the value for a key.
    # If the key already exists, update the value.
    def set(self, key, value):
        position = self.find(key)

        if position == -1:
            self.entries.append((key, value))

        else:
            self.entries[position] = (key, value)

    # Retrieve the value for a key.
    def get(self, key):
        position = self.find(key)

        if position == -1:
            return None

        return self.entries[position][1]
