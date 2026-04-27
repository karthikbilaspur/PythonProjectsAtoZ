import time
import uuid
import redis
from typing import Optional

class RedisDistributedLock:
    """
    Redis distributed lock using:
    - SET NX PX (atomic acquire)
    - Lua scripts (safe release & extend)

    Guarantees:
    - Mutual exclusion
    - Auto-expiry (no deadlock)
    - Owner-only release
    """

    UNLOCK_SCRIPT = """
    if redis.call("GET", KEYS[1]) == ARGV[1] then
        return redis.call("DEL", KEYS[1])
    else
        return 0
    end
    """

    EXTEND_SCRIPT = """
    if redis.call("GET", KEYS[1]) == ARGV[1] then
        return redis.call("PEXPIRE", KEYS[1], ARGV[2])
    else
        return 0
    end
    """

    def __init__(
        self,
        redis_client: redis.Redis,
        name: str,
        timeout: int = 10,
        blocking: bool = True,
        blocking_timeout: Optional[float] = None,
        sleep: float = 0.1,
    ):
        self.redis = redis_client
        self.key = f"lock:{name}"
        self.timeout_ms = int(timeout * 1000)
        self.blocking = blocking
        self.blocking_timeout = blocking_timeout
        self.sleep = sleep
        self.token = str(uuid.uuid4())

        self._unlock_script = self.redis.register_script(self.UNLOCK_SCRIPT)
        self._extend_script = self.redis.register_script(self.EXTEND_SCRIPT)

    # ----------------------------
    # Acquire
    # ----------------------------
    def acquire(self) -> bool:
        if not self.blocking:
            return self._try_acquire()

        deadline = (
            time.time() + self.blocking_timeout
            if self.blocking_timeout is not None
            else None
        )

        while True:
            if self._try_acquire():
                return True

            if deadline and time.time() > deadline:
                return False

            time.sleep(self.sleep)

    def _try_acquire(self) -> bool:
        try:
            return self.redis.set(
                self.key,
                self.token,
                nx=True,
                px=self.timeout_ms,
            ) is True
        except redis.RedisError:
            return False

    # ----------------------------
    # Release
    # ----------------------------
    def release(self) -> bool:
        try:
            result = self._unlock_script(
                keys=[self.key],
                args=[self.token],
            )
            return result == 1
        except redis.RedisError:
            return False

    # ----------------------------
    # Extend TTL
    # ----------------------------
    def extend(self, additional_time: int) -> bool:
        try:
            result = self._extend_script(
                keys=[self.key],
                args=[self.token, int(additional_time * 1000)],
            )
            return result == 1
        except redis.RedisError:
            return False

    # ----------------------------
    # Context Manager Support
    # ----------------------------
    def __enter__(self):
        if not self.acquire():
            raise TimeoutError("Failed to acquire lock")
        return self

    def __exit__(self, exc_type, exc, tb):
        self.release()