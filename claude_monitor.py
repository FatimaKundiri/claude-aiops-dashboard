import anthropic
import csv
import os
import time
from datetime import datetime
from dotenv import load_dotenv

load_dotenv()

LOG_FILE = "logs/usage_log.csv"
COST_PER_INPUT_TOKEN  = 0.000003   # $3 per 1M input tokens (Sonnet)
COST_PER_OUTPUT_TOKEN = 0.000015   # $15 per 1M output tokens

def ensure_log_file():
    """Create the log file with headers if it doesn't exist."""
    os.makedirs("logs", exist_ok=True)
    if not os.path.exists(LOG_FILE):
        with open(LOG_FILE, "w", newline="") as f:
            writer = csv.writer(f)
            writer.writerow([
                "timestamp", "prompt_preview", "input_tokens",
                "output_tokens", "latency_ms", "estimated_cost_usd",
                "status", "error_message"
            ])

def call_claude(prompt: str, run_label: str = "") -> dict:
    """
    Call Claude, measure performance, log everything.
    Returns a dict with all metrics.
    """
    client = anthropic.Anthropic(api_key=os.getenv("ANTHROPIC_API_KEY"))
    ensure_log_file()

    timestamp   = datetime.now().isoformat()
    start_time  = time.time()
    status      = "success"
    error_msg   = ""
    input_tok   = 0
    output_tok  = 0
    response_text = ""

    try:
        message = client.messages.create(
            model="claude-haiku-4-5-20251001",
            max_tokens=512,
            messages=[{"role": "user", "content": prompt}]
        )
        input_tok     = message.usage.input_tokens
        output_tok    = message.usage.output_tokens
        response_text = message.content[0].text

    except anthropic.APIConnectionError as e:
        status    = "error"
        error_msg = f"Connection error: {e}"
    except anthropic.RateLimitError:
        status    = "error"
        error_msg = "Rate limit hit"
    except anthropic.APIStatusError as e:
        status    = "error"
        error_msg = f"API error {e.status_code}: {e.message}"

    latency_ms    = round((time.time() - start_time) * 1000)
    estimated_cost = round(
        (input_tok * COST_PER_INPUT_TOKEN) +
        (output_tok * COST_PER_OUTPUT_TOKEN), 6
    )

    # Log to CSV
    with open(LOG_FILE, "a", newline="") as f:
        writer = csv.writer(f)
        writer.writerow([
            timestamp,
            (run_label or prompt)[:60],
            input_tok,
            output_tok,
            latency_ms,
            estimated_cost,
            status,
            error_msg
        ])

    return {
        "timestamp":      timestamp,
        "input_tokens":   input_tok,
        "output_tokens":  output_tok,
        "latency_ms":     latency_ms,
        "cost":           estimated_cost,
        "status":         status,
        "error":          error_msg,
        "response":       response_text
    }


if __name__ == "__main__":
    # Test prompts — FAM-relevant (apparel business context)
    prompts = [
        ("Summarize in one sentence why activewear is growing in retail.", "retail_summary"),
        ("List 3 operational metrics a clothing brand should track.", "ops_metrics"),
        ("What does AI governance mean for an apparel company?", "ai_governance"),
    ]

    print("Running Claude API calls and logging metrics...\n")
    for prompt, label in prompts:
        result = call_claude(prompt, label)
        print(f"[{result['status'].upper()}] {label}")
        print(f"  Tokens: {result['input_tokens']} in / {result['output_tokens']} out")
        print(f"  Latency: {result['latency_ms']}ms")
        print(f"  Cost: ${result['cost']}")
        if result['status'] == 'error':
            print(f"  Error: {result['error']}")
        print()
