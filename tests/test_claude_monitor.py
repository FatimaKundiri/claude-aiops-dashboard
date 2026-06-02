import csv
import os
import sys
import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from claude_monitor import call_claude, ensure_log_file, LOG_FILE

def test_log_file_created():
    """Log file and headers should be created on first run."""
    ensure_log_file()
    assert os.path.exists(LOG_FILE)
    with open(LOG_FILE) as f:
        headers = f.readline().strip().split(",")
    assert "timestamp" in headers
    assert "estimated_cost_usd" in headers
    assert "status" in headers

def test_successful_api_call():
    """A real API call should return success status with token counts."""
    result = call_claude("Say hello in one word.", "test_success")
    assert result["status"] == "success"
    assert result["input_tokens"] > 0
    assert result["output_tokens"] > 0
    assert result["latency_ms"] > 0
    assert result["cost"] > 0

def test_call_logged_to_csv():
    """Every call must be written to the CSV log."""
    call_claude("What is 2+2?", "test_log")
    with open(LOG_FILE) as f:
        rows = list(csv.DictReader(f))
    labels = [r["prompt_preview"] for r in rows]
    assert any("test_log" in label for label in labels)

def test_cost_calculation():
    """Cost should always be a positive float."""
    result = call_claude("One word only: yes or no?", "test_cost")
    if result["status"] == "success":
        assert isinstance(result["cost"], float)
        assert result["cost"] >= 0

def test_error_handling():
    """Bad API key should log an error, not crash."""
    original = os.environ.get("ANTHROPIC_API_KEY")
    os.environ["ANTHROPIC_API_KEY"] = "sk-invalid-key-for-testing"
    result = call_claude("This should fail.", "test_error")
    assert result["status"] == "error"
    assert result["error"] != ""
    if original:
        os.environ["ANTHROPIC_API_KEY"] = original