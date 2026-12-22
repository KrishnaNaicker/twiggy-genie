import uvicorn
from fastapi import FastAPI

from app.main import create_app
from app.settings import Settings


def server_config(app: FastAPI, port: int) -> uvicorn.Config:
    # With proxy headers on, uvicorn would replace the peer address with X-Forwarded-For, which
    # callers control and could use to dodge the rate limit.
    return uvicorn.Config(app, host="0.0.0.0", port=port, proxy_headers=False)  # noqa: S104


def main() -> None:
    settings = Settings()
    uvicorn.Server(server_config(create_app(settings), settings.port)).run()


if __name__ == "__main__":
    main()
