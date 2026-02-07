# utils/retry.py
# Simple retry-with-backoff wrapper for Gemini generate_content calls.

import time
import random


def generate_with_retry(model, prompt, generation_config=None, max_retries=3, base_delay=2.0):
    """
    Call model.generate_content() with exponential backoff on 429 errors.

    Args:
        model:             A genai.GenerativeModel instance.
        prompt:            The prompt string (or list of parts) to send.
        generation_config: Optional dict of generation config params.
        max_retries:       Number of retry attempts (default 3).
        base_delay:        Base delay in seconds before first retry (default 2).

    Returns:
        The response object from generate_content.

    Raises:
        The last exception if all retries are exhausted.
    """
    last_exc = None
    for attempt in range(max_retries + 1):
        try:
            kwargs = {}
            if generation_config:
                kwargs["generation_config"] = generation_config
            return model.generate_content(prompt, **kwargs)
        except Exception as e:
            last_exc = e
            error_str = str(e).lower()
            # Only retry on rate-limit (429) or transient server errors (500/503)
            is_retryable = "429" in error_str or "resource exhausted" in error_str \
                           or "500" in error_str or "503" in error_str
            if not is_retryable or attempt >= max_retries:
                raise
            # Exponential backoff with jitter
            delay = base_delay * (2 ** attempt) + random.uniform(0, 1)
            print(f"[retry] Attempt {attempt + 1} failed ({e}). Retrying in {delay:.1f}s...")
            time.sleep(delay)

    raise last_exc
