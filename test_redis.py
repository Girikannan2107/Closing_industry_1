import redis
from dotenv import load_dotenv
import os

load_dotenv()

r = redis.from_url(os.getenv("REDIS_URL"))

print("Ping:", r.ping())

r.set("status", "connected")

print("Status:", r.get("status").decode())