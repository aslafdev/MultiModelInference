import redis


class RedisConnectionManager:
    def __init__(
        self,
        host: str = "localhost",
        port: int = 6379,
        max_connections: int = 3,
        decode_responses: bool = True,
    ) -> None:
        self._pool = redis.ConnectionPool(
            host=host,
            port=port,
            max_connections=max_connections,
            decode_responses=decode_responses,
        )

    def get_client(self) -> redis.Redis:
        return redis.Redis(connection_pool=self._pool)
