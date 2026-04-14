"""
Structured Logging Utility (Phase 4)
Provides centralized structured logging with correlation IDs.

Features:
- JSON formatted logs for production
- Context-aware logging (correlation IDs, user IDs)
- Structured log levels
- Log rotation support
- Performance metrics
"""

import structlog
import logging
import sys
from typing import Any, Dict
from datetime import datetime
import traceback


def configure_logging(log_level: str = 'INFO', json_logs: bool = True):
    """
    Configure structlog for the application.

    Args:
        log_level: Logging level (DEBUG, INFO, WARNING, ERROR, CRITICAL)
        json_logs: Whether to output JSON logs (True for production)
    """
    # Configure standard library logging
    logging.basicConfig(
        format="%(message)s",
        stream=sys.stdout,
        level=getattr(logging, log_level.upper(), logging.INFO)
    )

    # Configure structlog processors
    processors = [
        # Add log level
        structlog.stdlib.add_log_level,
        # Add logger name
        structlog.stdlib.add_logger_name,
        # Add timestamp
        structlog.processors.TimeStamper(fmt="iso"),
        # Add call stack info for errors
        structlog.processors.StackInfoRenderer(),
        # Format exception info
        structlog.processors.format_exc_info,
    ]

    # Conditionally add JSON renderer or console renderer
    if json_logs:
        processors.append(structlog.processors.JSONRenderer())
    else:
        # Console renderer with colors
        processors.append(structlog.dev.ConsoleRenderer())

    # Configure structlog
    structlog.configure(
        processors=processors,
        wrapper_class=structlog.stdlib.BoundLogger,
        context_class=dict,
        logger_factory=structlog.stdlib.LoggerFactory(),
        cache_logger_on_first_use=True,
    )


def get_logger(name: str = None):
    """
    Get a configured logger instance.

    Args:
        name: Logger name (usually __name__)

    Returns:
        Configured logger instance
    """
    return structlog.get_logger(name)


class MetricsLogger:
    """
    Metrics logger for tracking key application metrics.
    """

    def __init__(self, logger=None):
        self.logger = logger or get_logger('metrics')

    def log_request(self, endpoint: str, method: str, status_code: int,
                  duration_ms: float, user_id: str = None):
        """
        Log HTTP request metrics.

        Args:
            endpoint: Request endpoint path
            method: HTTP method
            status_code: Response status code
            duration_ms: Request duration in milliseconds
            user_id: User ID (if available)
        """
        self.logger.info(
            "http_request",
            endpoint=endpoint,
            method=method,
            status_code=status_code,
            duration_ms=duration_ms,
            user_id=user_id
        )

    def log_ai_call(self, model: str, duration_ms: float,
                  tokens_used: int = None, success: bool = True,
                  error: str = None):
        """
        Log AI API call metrics.

        Args:
            model: AI model used
            duration_ms: API call duration in milliseconds
            tokens_used: Number of tokens used
            success: Whether the call was successful
            error: Error message if failed
        """
        if success:
            self.logger.info(
                "ai_api_call",
                model=model,
                duration_ms=duration_ms,
                tokens_used=tokens_used,
                success=True
            )
        else:
            self.logger.error(
                "ai_api_call",
                model=model,
                duration_ms=duration_ms,
                success=False,
                error=error
            )

    def log_worker_job(self, review_id: str, phase: str = None,
                    duration_ms: float = None, success: bool = True,
                    error: str = None):
        """
        Log background worker job metrics.

        Args:
            review_id: Review ID being processed
            phase: Current processing phase
            duration_ms: Job duration in milliseconds
            success: Whether the job succeeded
            error: Error message if failed
        """
        if success:
            self.logger.info(
                "worker_job",
                review_id=review_id,
                phase=phase,
                duration_ms=duration_ms,
                success=True
            )
        else:
            self.logger.error(
                "worker_job",
                review_id=review_id,
                phase=phase,
                success=False,
                error=error
            )

    def log_quota_check(self, user_id: str, plan: str,
                     allowed: int, used: int, exceeded: bool = False):
        """
        Log quota check metrics.

        Args:
            user_id: User ID
            plan: User's subscription plan
            allowed: Allowed quota
            used: Current usage
            exceeded: Whether quota was exceeded
        """
        if exceeded:
            self.logger.warning(
                "quota_exceeded",
                user_id=user_id,
                plan=plan,
                allowed=allowed,
                used=used,
                exceeded=True
            )
        else:
            self.logger.info(
                "quota_check",
                user_id=user_id,
                plan=plan,
                allowed=allowed,
                used=used,
                exceeded=False
            )

    def log_cache_hit(self, key: str, hit: bool):
        """
        Log cache hit/miss metrics.

        Args:
            key: Cache key
            hit: Whether cache hit (True) or miss (False)
        """
        self.logger.info(
            "cache_access",
            key=key,
            hit=hit
        )


class PerformanceTracker:
    """
    Performance tracker for measuring code execution time.
    """

    def __init__(self, logger=None):
        self.logger = logger or get_logger('performance')

    def track(self, operation: str):
        """
        Context manager for tracking operation performance.

        Usage:
            with PerformanceTracker().track('database_query'):
                # perform operation
        """
        return _PerformanceTrackerContext(self.logger, operation)


class _PerformanceTrackerContext:
    """Context manager for performance tracking."""

    def __init__(self, logger, operation):
        self.logger = logger
        self.operation = operation
        self.start_time = None

    def __enter__(self):
        self.start_time = datetime.now()
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        end_time = datetime.now()
        duration_ms = (end_time - self.start_time).total_seconds() * 1000

        if exc_type is None:
            self.logger.info(
                "operation_completed",
                operation=self.operation,
                duration_ms=duration_ms
            )
        else:
            self.logger.error(
                "operation_failed",
                operation=self.operation,
                duration_ms=duration_ms,
                error=str(exc_val),
                error_type=exc_type.__name__,
                traceback=traceback.format_exception(exc_type, exc_val, exc_tb)
            )


# Global instances
configure_logging()
metrics_logger = MetricsLogger()

# Convenience functions
def get_metrics_logger() -> MetricsLogger:
    """Get the global metrics logger instance."""
    return metrics_logger


def get_performance_tracker() -> PerformanceTracker:
    """Get a new performance tracker instance."""
    return PerformanceTracker()
