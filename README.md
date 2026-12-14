# Redis task list

Run these commands in PowerShell from this directory with Python and Docker Desktop installed.

```powershell
python -m pip install -r requirements.txt
docker run -d --name todo-redis -p 127.0.0.1:6379:6379 -v todo-data:/data redis:7-alpine redis-server --appendonly yes
```

Skip the Docker command if Redis is already running locally on port 6379.
To use a different server, set `$env:REDIS_URL = "redis://127.0.0.1:6389/0"` with the appropriate address.

## Interactive menu

```powershell
python todo.py
```

Enter **1** to add a task or **2** to view tasks and their IDs.
Choose **3** to mark a task complete or **4** to delete it, then enter its ID.
The menu repeats until you choose **5** to exit.

## Individual commands

```powershell
python todo.py add "Buy milk"
python todo.py list
python todo.py done 1
python todo.py list
python todo.py delete 1
```

Use the ID printed by `add` in place of 1. All users of the same Redis database share one list.
Redis stores titles in a hash, completion flags in a sorted set, and the last ID in a counter.
The keys start with `todo:`.

Stop the container with `docker stop todo-redis` and resume it with `docker start todo-redis`. The Docker volume retains the data.
