import os
import redis

redis_client = redis.Redis.from_url(
    os.getenv("REDIS_URL"),
    decode_responses=True
)

def test_redis_connection():
    try:
        redis_client.ping()
        print("Redis connection successful!")
    except redis.RedisError as e:
        print(f"Redis connection failed: {e}")


