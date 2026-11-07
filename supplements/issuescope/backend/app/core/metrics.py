"""Small process-local Prometheus RED registry and pure ASGI middleware.

Labels contain only bounded HTTP methods, registered route templates and status
codes. Request bodies, query strings, raw paths, users and credentials are never
exported. A registry belongs to one application/worker, not to the module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math
from pathlib import Path
import os
import threading
import time

from starlette.types import ASGIApp, Message, Receive, Scope, Send

# 耗时桶的单位是秒；每个 le 桶统计耗时不超过其上界的请求。
BUCKETS = (0.001, 0.0025, 0.005, 0.01, 0.02, 0.05, 0.1, 0.2, 0.5, 1, 2, 5, 10, math.inf)
METHODS = frozenset({"GET", "POST", "PUT", "PATCH", "DELETE", "HEAD", "OPTIONS", "TRACE", "CONNECT"})


@dataclass
class Observation:
    count: int = 0
    seconds: float = 0.0
    buckets: list[int] = field(default_factory=lambda: [0] * len(BUCKETS))


def quoted(value: str) -> str:
    return '"' + value.replace('\\', '\\\\').replace('\n', '\\n').replace('"', '\\"') + '"'


class REDMetrics:
    def __init__(self) -> None:
        self._lock = threading.Lock()
        # 按请求方法、路由模板和状态码分组，避免使用用户输入作为标签。
        self._observations: dict[tuple[str, str, int], Observation] = {}

    def observe(self, method: str, route: str, code: int, seconds: float) -> None:
        method = method if method in METHODS else "OTHER"
        # 多个并发请求可能同时更新同一组指标。
        with self._lock:
            value = self._observations.setdefault((method, route, code), Observation())
            value.count += 1
            value.seconds += seconds
            # Prometheus 直方图使用累计桶：一次观测计入所有满足上界的桶。
            for i, bound in enumerate(BUCKETS):
                if seconds <= bound:
                    value.buckets[i] += 1

    def render(self) -> str:
        # 锁内复制快照，锁外渲染，避免输出期间长期阻塞请求更新。
        with self._lock:
            rows = [(key, value.count, value.seconds, value.buckets[:])
                    for key, value in sorted(self._observations.items())]
        out = [
            "# HELP http_requests_total Completed HTTP requests by method, route template and status.",
            "# TYPE http_requests_total counter",
            "# HELP http_request_duration_seconds ASGI duration through final response body, seconds.",
            "# TYPE http_request_duration_seconds histogram",
        ]
        for (method, route, code), count, seconds, buckets in rows:
            labels = f'method={quoted(method)},route={quoted(route)},code="{code}"'
            out.append(f"http_requests_total{{{labels}}} {count}")
            for bound, number in zip(BUCKETS, buckets):
                label = "+Inf" if math.isinf(bound) else str(float(bound))
                out.append(f'http_request_duration_seconds_bucket{{{labels},le="{label}"}} {number}')
            out.append(f"http_request_duration_seconds_sum{{{labels}}} {seconds:.12g}")
            out.append(f"http_request_duration_seconds_count{{{labels}}} {count}")
        out += ["# HELP process_cpu_seconds_total Process user and system CPU seconds.",
                "# TYPE process_cpu_seconds_total counter",
                f"process_cpu_seconds_total {time.process_time():.12g}"]
        # RSS is optional on non-Linux systems; do not export a fabricated zero.
        try:
            resident = int(Path('/proc/self/statm').read_text().split()[1]) * os.sysconf('SC_PAGE_SIZE')
        except (OSError, ValueError, IndexError):
            pass
        else:
            out += ["# HELP process_resident_memory_bytes Resident process memory in bytes.",
                    "# TYPE process_resident_memory_bytes gauge",
                    f"process_resident_memory_bytes {resident}"]
        return '\n'.join(out) + '\n'


class REDMiddleware:
    def __init__(self, app: ASGIApp, registry: REDMetrics) -> None:
        self.app = app
        self.registry = registry

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        # 不把 Prometheus 对 /metrics 的抓取计入业务请求。
        if scope['type'] != 'http' or scope.get('path') == '/metrics':
            await self.app(scope, receive, send)
            return
        # 单调时钟用于测量耗时，避免系统时间调整影响结果。
        started = time.perf_counter()
        status = 500
        recorded = False

        def record() -> None:
            nonlocal recorded
            if not recorded:
                # Newer FastAPI keeps include_router prefixes in this context;
                # older FastAPI/Starlette expose the full template on route.path.
                context = scope.get('fastapi', {}).get('effective_route_context')
                route = (getattr(context, 'path', None)
                         or getattr(scope.get('route'), 'path', '__unmatched__'))
                self.registry.observe(scope.get('method', 'OTHER'), route, status,
                                      time.perf_counter() - started)
                recorded = True

        async def measured_send(message: Message) -> None:
            nonlocal status
            if message['type'] == 'http.response.start':
                status = int(message['status'])
            await send(message)
            # 等到最后一个响应体发出后再记录，流式响应也统计完整耗时。
            if message['type'] == 'http.response.body' and not message.get('more_body', False):
                record()

        try:
            await self.app(scope, receive, measured_send)
        finally:
            # Pre-response exceptions count as 500 and are re-raised unchanged.
            # After response headers, retain the actual wire status.
            record()
