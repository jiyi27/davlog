import davlog as logger


def main() -> None:
    logger.configure(log_dir="logs", level="info")

    logger.bind_context(request_id="req-123", user_id=42)
    logger.info("chat_started", {"kb_id": 8})
    logger.info("chat_finished", {"message_count": 3})
    logger.clear_context()


if __name__ == "__main__":
    main()
