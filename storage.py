# storage.py permanently saves and recovers data
# Allows data to be recovered after restarting or crashing.


import json
import os
from collections.abc import Iterator
from pathlib import Path
from typing import Any

type Operation = list[Any]


# Constructor
class Storage:
    """Durable append-only log with one operation batch per line."""

    # Set default parameter
    def __init__(self, filename: str | Path = "data.db") -> None:
        """Open or create the persistent log at the specified path."""

        # Create file path object.
        self.path = Path(filename)
        self.path.touch(exist_ok=True)

    def append(self, operations: list[Operation]) -> None:
        """Append a JSON operation batch and synchronize it to disk.
        Each batch occupies one newline-terminated record.
        Flushing and synchronizing the file makes completed writes durable.
        """

        # Convert text to bytes.
        record = json.dumps(operations).encode("utf-8") + b"\n"

        with self.path.open("ab") as file:
            file.write(record)
            file.flush()
            os.fsync(file.fileno())

    def replay(self) -> Iterator[Operation]:
        """Yield persisted operations in their original order.
        Truncate an incomplete final record left by an interrupted write.
        Complete records are decoded and replayed to rebuild the index.
        """
        with self.path.open("r+b") as file:
            while True:
                start = file.tell()
                line = file.readline()

                if not line:
                    break

                # Discard an incomplete final record after a crash.
                if not line.endswith(b"\n"):
                    file.truncate(start)
                    file.flush()
                    os.fsync(file.fileno())

                    break

                yield from json.loads(line)
