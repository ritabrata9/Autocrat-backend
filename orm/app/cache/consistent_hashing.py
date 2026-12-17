import hashlib, bisect

class ConsistentHashing:

    def __init__(self):
        self.ring = []
        self.nodes = {}
        self.M = 2**32

    def get_hash(self, value):
        hash_int = int.from_bytes(hashlib.sha256(value.encode("utf-8")).digest(), "big")
        return hash_int % self.M

    def add_server(self, server):
        pos = self.get_hash(server)
        bisect.insort(self.ring, pos)
        self.nodes[pos] = server
        

    def remove_server(self, server):
        pos = self.get_hash(server)
        if pos not in self.nodes:
            return False
        self.nodes.pop(pos)
        idx = bisect.bisect_left(self.ring, pos)
        idx = idx % len(self.ring)

        if idx < len(self.ring) and self.ring[idx] == pos:
            del self.ring[idx]
            return True
        return False


    def get_server(self, key):
        if not self.ring:
            return None

        key_pos = self.get_hash(key)
        idx = bisect.bisect_left(self.ring, key_pos)

        idx %= len(self.ring)

        return self.nodes[self.ring[idx]]