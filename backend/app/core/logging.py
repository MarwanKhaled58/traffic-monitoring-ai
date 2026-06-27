"""
Logging configuration.

This module centralizes backend logging setup.
"""

import logging


def configure_logging() -> None:
    """
    Configure application logging.

    This is intentionally simple for the MVP.
    It can be extended later for file logs, JSON logs, or external monitoring.
    """

    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
    )