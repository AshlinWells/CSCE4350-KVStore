
# CSCE4350-KVStore

## Project Overview

A persistent key-value database developed for CSCE 4350:
Fundamentals of Database Systems at the University of North Texas.

The database was developed using Python without external
database engines or built-in dictionaries for indexing.

## Requirements

- Python 3.14 (development and CI environment)
- Git
- Ruff (development and linting only)

No third-party runtime dependencies are required.

## Running the Database

From the repository root:

    python -u main.py

Example commands:

    SET pet dog
    GET pet
    EXISTS pet
    DEL pet
    EXIT

## Supported Commands

| Command | Description |
|---|---|
| SET key value | Store or update a value |
| GET key | Retrieve a value |
| DEL key | Delete a key |
| EXISTS key | Check whether a key exists |
| MSET key value ... | Store multiple key-value pairs |
| MGET key ... | Retrieve multiple values |
| EXPIRE key seconds | Assign an expiration deadline |
| TTL key | Return remaining lifetime |
| RANGE start end | Retrieve sorted keys within a range |
| BEGIN | Start a transaction |
| COMMIT | Persist transaction changes |
| ABORT | Roll back transaction changes |
| HSET key field value | Store a hash field |
| HGET key field | Retrieve a hash field |
| HGETALL key | Retrieve all hash fields and values |
| LPUSH key value ... | Insert values at the beginning |
| RPUSH key value ... | Append values to a list |
| LRANGE key start end | Retrieve a range of list items |
| LPOP key | Remove the first list item |
| INCR key | Increment an integer value |
| DECR key | Decrement an integer value |
| FLUSHDB | Remove all database entries |
| EXIT | Close the database |

## Architecture

- main.py: Command parsing and standard input/output.
- database.py: Database operations and transaction management.
- index.py: Custom list-based linear-search index.
- storage.py: Append-only persistent storage and recovery.
- tests/test_database.py: Automated unit tests.
- pyproject.toml: Ruff configuration.
- .github/workflows/ci.yml: Continuous integration.

## Persistence and Recovery

Database changes are stored in data.db using an append-only
JSON log. Operations are replayed when the database starts.

Writes are flushed and synchronized to disk. Incomplete final
log records are discarded during recovery.

## Transactions

Transactions preserve snapshots of the primary and expiration
indexes. Operations remain in memory until COMMIT.

ABORT restores the original state. Committed operations are
written together as a single log record.

## Expiration

Expiration deadlines are stored as absolute Unix timestamps,
allowing expiration to continue across database restarts.

Expired keys are removed when accessed.

## Design Limitations

- Key lookup uses linear search.
- The append-only log grows as operations are performed.
- Designed for a single database process.
- Nested transactions are not supported.

## Testing

Run automated tests:

    python -m unittest discover -s tests -v

Run linting and formatting checks:

    python -m pip install ruff
    ruff check .
    ruff format --check .

The project includes 18 automated tests covering database
operations, persistence, expiration, transactions, and
incomplete log recovery.

GitHub Actions automatically runs linting, formatting checks,
and unit tests on pushes and pull requests to main.

## References

- Build Your Own Database: https://build-your-own.org/database/
- CSCE 4350 course materials and assignment instructions
- CSCE4350 Gradebot:
  https://github.com/jh125486/CSCE4350_gradebot

## AI Acknowledgment

ChatGPT was used throughout this project to assist with
implementation planning, code generation, explanations,
debugging, code review, testing, and documentation. 
Prompts included requests for step-by-step implementation instructions,
explanations of database methods and data structures, reviews of
source code, troubleshooting runtime errors, and verification
of test results against assignment requirements. 
I implemented the changes locally, reviewed the code, executed the tests,
and managed the GitHub repository and commit history.
