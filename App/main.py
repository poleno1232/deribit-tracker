import argparse

from api.fastapi import Api
from validation.config import create_config, Config
from checker.celery import CeleryApp


def celery_app(cfg: Config):
    app = CeleryApp(cfg)
    app.start_worker()

    return app

def api_app(cfg: Config):
    app = Api(cfg)

    return app

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("service", help="Service name")

    config = create_config()

    args = parser.parse_args()
    service = args.service

    if service == "checker":
        worker_app = celery_app(config)
    if service == "api":
        worker_app = api_app(config)
        worker_app.run()