from __future__ import annotations

import logging

from app.config import settings
from app.db import SessionLocal
from app.services.seed import SeedService

logger = logging.getLogger(__name__)


def main() -> None:
    if not settings.seed_demo_data:
        logger.warning("SEED_DEMO_DATA is false; skipping demo seed")
        return
    with SessionLocal() as session:
        created = SeedService(session).seed_if_empty()
    if created:
        logger.info("Demo data created")
    else:
        logger.info("Demo data already present; seed skipped")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    main()
