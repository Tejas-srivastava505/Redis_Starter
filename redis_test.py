import redis

r = redis.Redis(
    host="localhost",
    port=6379,
    db=0,
    decode_responses=True
)

print(r.ping())

r.set("name", "Tejas")
r.set("name", "Viraj")
print(r.get("name"))