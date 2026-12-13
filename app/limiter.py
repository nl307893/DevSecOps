from flask_limiter import Limiter
from flask_limiter.util import get_remote_address


# shortcut: counters live in process memory and use the direct client IP;
# use a shared storage for several workers and ProxyFix behind a reverse proxy.
limiter = Limiter(key_func=get_remote_address, storage_uri="memory://")
