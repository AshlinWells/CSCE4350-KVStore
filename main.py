# main.py receives commands and returns the results.
# Provides command line interface between the user, Gradebot,
# and the database engine.

import shlex
import sys

from database import Database


# Create database object.
# Automatically initializes storage and recovers previously saved data.
def main() -> None:
    """Read commands from standard input and print results to standard output.
    Recover the database at startup, validate arguments, and flush each
    response for interactive use and automated testing.
    Process commands until EXIT is received or the input stream closes.
    Uncommitted transaction changes are not persisted when the program exits.
    """

    database = Database()

    # Read input.
    for line in sys.stdin:
        # Parsing commands.
        # Prevents malformed input from crashing the program.

        try:
            parts = shlex.split(line)

        except ValueError:
            print("ERROR invalid input", flush=True)

            continue

        if not parts:
            continue

        command = parts[0].upper()
        args = parts[1:]

        if command == "EXIT" and not args:
            break

        # Two arguments:key and value.
        if command == "SET" and len(args) == 2:
            database.set(args[0], args[1])

            print("OK", flush=True)

        # Retrieve a string value.
        elif command == "GET" and len(args) == 1:
            value = database.get(args[0])

            if value is not None and not isinstance(value, str):
                print("ERROR wrong data type", flush=True)

            else:
                print("" if value is None else value, flush=True)

        # Delete a key and return whether it was removed.
        elif command == "DEL" and len(args) == 1:
            deleted = database.delete(args[0])

            print(int(deleted), flush=True)

        # Check whether a key exists.
        elif command == "EXISTS" and len(args) == 1:
            exists = database.exists(args[0])

            print(int(exists), flush=True)

        # Store multiple key-value pairs.
        elif command == "MSET" and len(args) >= 2 and len(args) % 2 == 0:
            pairs = list(zip(args[::2], args[1::2]))
            database.mset(pairs)

            print("OK", flush=True)

        # Retrieve multiple string values in the requested order.
        elif command == "MGET" and len(args) >= 1:
            values = database.mget(args)

            for value in values:
                print(
                    value if isinstance(value, str) else "nil",
                    flush=True,
                )

        # Set an expiration time in seconds.
        elif command == "EXPIRE" and len(args) == 2:
            try:
                seconds = int(args[1])
                expired = database.expire(args[0], seconds)

            except (ValueError, OverflowError):
                print("ERROR invalid expiration time", flush=True)

                continue

            print(int(expired), flush=True)

        # Retrieve the remaining lifetime of a key.
        elif command == "TTL" and len(args) == 1:
            print(database.ttl(args[0]), flush=True)

        # Retrieve keys within a lexicographical range.
        elif command == "RANGE" and len(args) == 2:
            keys = database.range_keys(args[0], args[1])

            for key in keys:
                print(key, flush=True)

            print("END", flush=True)

        # Start a transaction.
        elif command == "BEGIN" and not args:
            started = database.begin()

            print(
                "OK" if started else "ERROR transaction already active",
                flush=True,
            )

        # Commit a transaction.
        elif command == "COMMIT" and not args:
            committed = database.commit()

            print(
                "OK" if committed else "ERROR no active transaction",
                flush=True,
            )

        # Abort a transaction.
        elif command == "ABORT" and not args:
            aborted = database.abort()

            print(
                "OK" if aborted else "ERROR no active transaction",
                flush=True,
            )

        # Handle hash commands.
        elif command in ("HSET", "HGET", "HGETALL"):
            try:
                if command == "HSET" and len(args) == 3:
                    result = database.hset(args[0], args[1], args[2])

                    print(result, flush=True)

                elif command == "HGET" and len(args) == 2:
                    value = database.hget(args[0], args[1])

                    print("nil" if value is None else value, flush=True)

                elif command == "HGETALL" and len(args) == 1:
                    fields = database.hgetall(args[0])

                    if not fields:
                        print("", flush=True)

                    for field, value in fields:
                        print(field, flush=True)
                        print(value, flush=True)

                else:
                    print("ERROR invalid arguments", flush=True)

            except ValueError:
                print("ERROR wrong data type", flush=True)

        # Handle list commands.
        elif command in ("LPUSH", "RPUSH", "LRANGE", "LPOP"):
            try:
                if command == "LPUSH" and len(args) >= 2:
                    result = database.lpush(args[0], args[1:])

                    print(result, flush=True)

                elif command == "RPUSH" and len(args) >= 2:
                    result = database.rpush(args[0], args[1:])

                    print(result, flush=True)

                elif command == "LRANGE" and len(args) == 3:
                    try:
                        start = int(args[1])
                        end = int(args[2])

                    except ValueError:
                        print("ERROR invalid index", flush=True)

                        continue

                    items = database.lrange(args[0], start, end)

                    if not items:
                        print("", flush=True)

                    for item in items:
                        print(item, flush=True)

                elif command == "LPOP" and len(args) == 1:
                    value = database.lpop(args[0])

                    print("nil" if value is None else value, flush=True)

                else:
                    print("ERROR invalid arguments", flush=True)

            except ValueError:
                print("ERROR wrong data type", flush=True)

        # Handle integer counter commands.
        elif command in ("INCR", "DECR") and len(args) == 1:
            try:
                if command == "INCR":
                    result = database.incr(args[0])
                else:
                    result = database.decr(args[0])

                print(result, flush=True)

            except ValueError:
                print("ERROR value is not an integer", flush=True)

        # Remove all keys from the database.
        elif command == "FLUSHDB" and not args:
            database.flushdb()
            print("OK", flush=True)

        else:
            print("ERROR invalid command or arguments", flush=True)


if __name__ == "__main__":
    main()
