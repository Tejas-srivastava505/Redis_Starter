"""A small command-line task list stored in Redis."""

import argparse
import os

import redis
from redis.backoff import NoBackoff
from redis.retry import Retry


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", help="Omit to open the menu")
    commands.add_parser("add", help="Create a task").add_argument("title")
    commands.add_parser("list", help="Show all tasks")
    for name, help_text in [("done", "Complete a task"), ("delete", "Remove a task")]:
        commands.add_parser(name, help=help_text).add_argument("id", type=int)

    args = parser.parse_args()
    if args.command == "add" and not args.title.strip():
        parser.error("Enter a non-empty task title.")

    url = os.getenv("REDIS_URL", "redis://127.0.0.1:6379/0")
    try:
        with redis.Redis.from_url(
            url, decode_responses=True, socket_connect_timeout=2,
            socket_timeout=2, retry=Retry(NoBackoff(), 0),
        ) as db:
            if args.command:
                run(db, args)
            else:
                menu(db)
    except (EOFError, KeyboardInterrupt):
        print("\nGoodbye!")
    except LookupError as error:
        parser.exit(1, f"{error}\n")
    except ValueError:
        parser.exit(1, "Check the REDIS_URL setting and Redis data format.\n")
    except redis.RedisError as error:
        parser.exit(1, f"Redis error ({type(error).__name__}). Check Redis and REDIS_URL.\n")


def menu(db):
    choices = {"1": "add", "2": "list", "3": "done", "4": "delete"}
    while True:
        print("\nRedis To-Do")
        print("1. Add a task\n2. View tasks\n3. Mark a task complete\n4. Delete a task\n5. Exit")
        choice = input("Choose an option (1-5): ").strip()
        if choice == "5":
            print("Goodbye!")
            return
        if choice not in choices:
            print("Please enter a number from 1 to 5.")
            continue

        args = argparse.Namespace(command=choices[choice])
        if args.command == "add":
            args.title = input("Task title: ").strip()
            if not args.title:
                print("Enter a non-empty task title.")
                continue
        elif args.command in ("done", "delete"):
            try:
                args.id = int(input("Task ID: "))
                if args.id < 1:
                    raise ValueError
            except ValueError:
                print("Enter a positive whole number for the task ID.")
                continue

        try:
            run(db, args)
        except LookupError as error:
            print(error)
        except redis.RedisError as error:
            print(f"Redis error ({type(error).__name__}). Check Redis and REDIS_URL.")


def run(db, args):
    # Each sorted set member is a task ID. Its score is 0 (open) or 1 (done).
    titles = "todo:titles"
    status = "todo:status"
    if args.command == "add":
        task_id = db.incr("todo:next_id")
        with db.pipeline() as tx:
            tx.hset(titles, task_id, args.title.strip())
            tx.zadd(status, {task_id: 0})
            tx.execute()
        print(f"Added task {task_id}.")
    elif args.command == "list":
        with db.pipeline() as tx:
            tx.hgetall(titles)
            tx.zrangebyscore(status, 1, 1)
            tasks, completed = tx.execute()
        done = set(completed)
        if not tasks:
            print("No tasks yet.")
        for task_id in sorted(tasks, key=int):
            mark = "x" if task_id in done else " "
            print(f"[{mark}] {task_id}  {tasks[task_id]}")
    elif args.command == "done":
        # XX prevents recreating a deleted task. CH counts score changes.
        if db.zadd(status, {args.id: 1}, xx=True, ch=True):
            print(f"Completed task {args.id}.")
        elif db.zscore(status, args.id) is not None:
            print(f"Task {args.id} is already complete.")
        else:
            raise LookupError(f"Task {args.id} not found.")
    elif args.command == "delete":
        with db.pipeline() as tx:
            tx.hdel(titles, args.id)
            tx.zrem(status, args.id)
            removed, _ = tx.execute()
        if not removed:
            raise LookupError(f"Task {args.id} not found.")
        print(f"Deleted task {args.id}.")


if __name__ == "__main__":
    main()
