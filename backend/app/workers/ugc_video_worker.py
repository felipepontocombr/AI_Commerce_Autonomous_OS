from __future__ import annotations

import os


def main() -> None:
    from redis import Redis
    from rq import Queue, Worker

    redis_url = os.getenv("REDIS_URL", "redis://redis:6379/0")
    queue_name = os.getenv("UGC_VIDEO_QUEUE", "ugc-video")
    connection = Redis.from_url(redis_url)
    queue = Queue(queue_name, connection=connection)
    worker = Worker([queue], connection=connection, name="ugc-video-worker")
    worker.work(with_scheduler=False)


if __name__ == "__main__":
    main()
