from typing import Tuple

class RetryPolicy:
    @staticmethod
    def should_retry(error_code: str, attempt_number: int) -> Tuple[bool, int]:
        """
        Returns (should_retry, delay_in_seconds)
        """
        max_attempts = 3
        
        if attempt_number >= max_attempts:
            return False, 0
            
        retryable_errors = ["NETWORK_TIMEOUT", "RATE_LIMIT", "TEMPORARY_PROVIDER", "TIMEOUT_AFTER_SIDE_EFFECT"]
        non_retryable_errors = ["UNAUTHORIZED", "INVALID_REQUEST", "INVALID_DOCUMENT", "DUPLICATE"]
        
        if error_code in non_retryable_errors:
            return False, 0
            
        if error_code in retryable_errors:
            # Deterministic exponential backoff
            delay = 30 * (2 ** (attempt_number - 1)) # 30s, 60s, 120s
            return True, delay
            
        # Default fallback
        return False, 0
