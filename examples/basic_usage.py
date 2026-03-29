import davlog as logger


def main() -> None:
    logger.configure(log_dir="logs", level="info")

    logger.info("app_started", {"port": 8000})
    logger.warning("quota_near_limit", {"user_id": 123, "used": 92})

    try:
        1 / 0
    except Exception as exc:
        logger.error("division_failed", {"input": "1/0"}, exc=exc)


if __name__ == "__main__":
    main()
