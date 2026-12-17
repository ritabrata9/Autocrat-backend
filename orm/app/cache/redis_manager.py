
import redis
from app.cache.consistent_hashing import ConsistentHashing

class RedisManager:

    def __init__(self):

        self.hash_ring = ConsistentHashing()
        self.redis_clients = {}

        servers = {
            "redis-A": "redis://redis:6379",
            "redis-B": "redis://redis-b:6379",
            "redis-C": "redis://redis-c:6379"
        }

        for server, url in servers.items():

            client = redis.Redis.from_url(
                url,
                decode_responses=True
            )

            self.redis_clients[server] = client
            self.hash_ring.add_server(server)

    def get_client(self, key):

        server = self.hash_ring.get_server(key)

        return self.redis_clients[server]

    def set(self, key, value, ex=60):

        client = self.get_client(key)
        return client.set(key, value, ex=ex)

    def get(self, key):

        client = self.get_client(key)
        return client.get(key)
