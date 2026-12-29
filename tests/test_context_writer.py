"""Integration test for claude-context-writer, the statusLine wrapper that writes
the per-session context sidecar.
"""

import json
import subprocess
import uuid
from pathlib import Path

REPO_ROOT = Path(__file__).parent.parent
CONTEXT_WRITER = REPO_ROOT / "scripts" / "hooks" / "claude-context-writer"


def test_writes_usage_cwd_and_model():
    sid = f"cw-test-{uuid.uuid4().hex[:8]}"
    meta = Path(f"/tmp/claude-context-{sid}.meta")
    payload = {
        "session_id": sid,
        "context_window": {
            "current_usage": {
                "input_tokens": 10000,
                "cache_creation_input_tokens": 5000,
                "cache_read_input_tokens": 5000,
            },
            "context_window_size": 200000,
        },
        "workspace": {"current_dir": "/home/user/work"},
        "model": {"id": "claude-opus-5-6"},
    }
    try:
        result = subprocess.run(
            [str(CONTEXT_WRITER)],
            input=json.dumps(payload),
            capture_output=True,
            text=True,
            timeout=5,
            check=False,
        )

        assert result.returncode == 0
        assert meta.read_text().splitlines() == [
            "pct=10",  # 20000 / 200000
            "cwd=/home/user/work",
            "model=claude-opus-5-6",
        ]
    finally:
        meta.unlink(missing_ok=True)
