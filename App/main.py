import argparse

from validation.config import create_config, Config
from checker.celery import CeleryApp


def celery_app(cfg: Config):
    app = CeleryApp(cfg)
    app.start_worker()

    return app

if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument("service", help="Service name")

    config = create_config()

    args = parser.parse_args()
    service = args.service

    if service == "checker":
        worker_app = celery_app(config)

