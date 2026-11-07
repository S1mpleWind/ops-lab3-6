import asyncio
import re

from fastapi import FastAPI, HTTPException
from fastapi.responses import Response, StreamingResponse
import httpx
import pytest

from app.core.metrics import REDMetrics, REDMiddleware


def instrumented():
    app = FastAPI()
    registry = REDMetrics()
    app.add_middleware(REDMiddleware, registry=registry)

    @app.get('/items/{item_id}')
    async def item(item_id: str):
        return {'id': item_id}

    @app.get('/broken')
    async def broken():
        raise RuntimeError('test failure')

    @app.get('/unavailable')
    async def unavailable():
        raise HTTPException(503)

    @app.get('/stream')
    async def stream():
        async def chunks():
            yield b'a'
            await asyncio.sleep(0.02)
            yield b'b'
        return StreamingResponse(chunks())

    @app.get('/metrics')
    async def metrics():
        return Response(registry.render(), media_type='text/plain; version=0.0.4')
    return app, registry


@pytest.mark.asyncio
async def test_counts_statuses_bounded_paths_and_excludes_scrapes():
    app, registry = instrumented()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app, raise_app_exceptions=False), base_url='http://test') as client:
        for i in range(12):
            assert (await client.get(f'/items/{i}?token=private')).status_code == 200
            assert (await client.get(f'/missing/{i}')).status_code == 404
        assert (await client.get('/broken')).status_code == 500
        assert (await client.get('/unavailable')).status_code == 503
        first = (await client.get('/metrics')).text
        second = (await client.get('/metrics')).text
    counters = lambda s: [l for l in s.splitlines() if l.startswith('http_')]
    assert counters(first) == counters(second)
    assert 'private' not in second and '/missing/' not in second
    assert 'route="/items/{item_id}",code="200"} 12' in second
    assert 'route="__unmatched__",code="404"} 12' in second
    assert 'route="/broken",code="500"} 1' in second
    assert 'route="/unavailable",code="503"} 1' in second
    assert 'route="/metrics"' not in second
    for value in registry._observations.values():
        assert value.buckets[-1] == value.count
        assert value.buckets == sorted(value.buckets)


@pytest.mark.asyncio
async def test_stream_duration_includes_last_body_and_registry_isolation():
    app, registry = instrumented()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        assert (await client.get('/stream')).content == b'ab'
    value = registry._observations[('GET', '/stream', 200)]
    assert value.count == 1 and value.seconds >= 0.02
    assert REDMetrics()._observations == {}


@pytest.mark.asyncio
async def test_real_application_exposes_metrics():
    from app.main import create_app
    app = create_app()
    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url='http://test') as client:
        result = await client.post('/api/issues/analyze', json={'title': 'Bug: crash', 'body': 'A reproducible crash', 'labels': ['bug']})
        assert result.status_code == 200
        response = await client.get('/metrics')
    assert response.headers['content-type'].startswith('text/plain')
    assert 'route="/api/issues/analyze",code="200"} 1' in response.text
    assert re.search(r'^process_cpu_seconds_total [0-9.]', response.text, re.M)
