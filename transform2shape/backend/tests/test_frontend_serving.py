import asyncio

import httpx

import app.main as main


def test_backend_serves_frontend_and_preserves_api_404(
    tmp_path, monkeypatch
) -> None:
    assets = tmp_path / "assets"
    assets.mkdir(parents=True)
    (tmp_path / "index.html").write_text(
        "<div id='root'></div>", encoding="utf-8"
    )
    (assets / "app.js").write_text("console.log('app');", encoding="utf-8")
    monkeypatch.setattr(main, "FRONTEND_DIST", tmp_path)

    async def _run():
        async with httpx.AsyncClient(
            transport=httpx.ASGITransport(app=main.app),
            base_url="http://test",
        ) as client:
            root = await client.get("/")
            spa_route = await client.get("/studio")
            asset = await client.get("/assets/app.js")
            missing_api = await client.get("/api/not-a-route")

            assert root.status_code == 200
            assert root.text == "<div id='root'></div>"
            assert spa_route.status_code == 200
            assert spa_route.text == root.text
            assert asset.status_code == 200
            assert asset.text == "console.log('app');"
            assert missing_api.status_code == 404
            assert missing_api.json() == {"detail": "API route not found."}

    asyncio.run(_run())
