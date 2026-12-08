import asyncio
import httpx
from app.main import app


def test_health_endpoint():
    async def _run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            res = await client.get("/api/health")
            assert res.status_code == 200
            assert res.json()["status"] == "ok"

    asyncio.run(_run())


def test_capabilities_endpoint():
    async def _run():
        async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://test") as client:
            res = await client.get("/api/capabilities")
            assert res.status_code == 200
            data = res.json()
            assert "device_active" in data
            assert "triposr_available" in data
            assert "sf3d_available" in data
            assert "active_reconstruction_backend" in data
            assert set(data["supported_export_formats"]) == {"glb", "obj", "stl"}

    asyncio.run(_run())
