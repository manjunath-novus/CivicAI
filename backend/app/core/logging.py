import logging

from logging.config import dictConfig

from .config import get_settings


def configure_logging():

    settings = get_settings()

    logging_config = {

        "version": 1,

        "disable_existing_loggers": False,

        "formatters": {

            "default": {

                "format": (
                    "%(asctime)s | "
                    "%(levelname)s | "
                    "%(name)s | "
                    "%(message)s"
                )
            }
        },

        "handlers": {

            "console": {

                "class": "logging.StreamHandler",

                "formatter": "default",

                "stream": "ext://sys.stdout"
            }
        },

        "root": {

            "handlers": ["console"],

            "level": settings.LOG_LEVEL
        }
    }

    dictConfig(logging_config)


def get_logger(name: str):

    return logging.getLogger(name)