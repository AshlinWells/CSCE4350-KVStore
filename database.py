# database.py coordinates database operations
# Connects memory and persistent storage.


from index import Index
from storage import Storage


# When object is created, it initializes an empty index,
# opens or creates its persistent storage file,
# and replays every saved operation.
class Database:
    """Coordinates the in-memory index and persistent log."""

    def __init__(self, filename="data.db"):
        self.index = Index()
        self.storage = Storage(filename)

        for operation in self.storage.replay():
            self.apply(operation)

    def apply(self, operation):

        # Unpack the operation into its components.
        command, key, value = operation

        if command == "SET":
            self.index.set(key, value)

        # Generate exception for unsupported operations.
        else:
            raise ValueError(f"Unknown log operation: {command}")

    # Set the value for a key.
    # Saves the operation to persistent storage and applies it to the index.
    def set(self, key, value):
        operation = ["SET", key, value]
        self.storage.append([operation])
        self.apply(operation)

    # Retrieve the value for a key.
    def get(self, key):
        return self.index.get(key)
