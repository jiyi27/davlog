from pathlib import Path

import davlog as logger


def test_smoke(tmp_path: Path) -> None:
    log_dir = tmp_path / "logs"
    logger.configure(app_name="davlog-test", log_dir=str(log_dir), level="debug")
    logger.bind_context(request_id="req-1")
    logger.info("smoke", {"ok": True})
    logger.clear_context()

    files = list(log_dir.glob("*.info.log"))
    assert files
    content = files[0].read_text(encoding="utf-8")
    assert "smoke" in content
    assert "req-1" in content
