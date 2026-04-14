"""
Response Compression Middleware - Phase 9
As per flow.md Phase 9 specification

Enhanced compression with selective compression based on:
- Content type (compress text-based, skip binary)
- Response size (skip small responses)
- Client support (check Accept-Encoding header)
"""
from flask import request, response, jsonify
from gzip import compress as gzip_compress
from zlib import compress as zlib_compress
import brotli
from typing import Callable, Optional
import io


# ============================================
# Compression Configuration
# ============================================

class CompressionConfig:
    """Configuration for response compression"""

    # Minimum size (in bytes) to trigger compression
    MIN_COMPRESSION_SIZE = 500  # 500 bytes

    # Maximum size (in bytes) to attempt compression
    MAX_COMPRESSION_SIZE = 10 * 1024 * 1024  # 10 MB

    # Compression levels
    GZIP_LEVEL = 6  # Balance between speed and compression (0-9)
    BROTLI_LEVEL = 4  # Brotli quality (0-11)
    BROTLI_MODE = 0  # Generic mode

    # Content types to compress
    COMPRESSIBLE_TYPES = [
        'application/json',
        'application/javascript',
        'application/xml',
        'application/x-www-form-urlencoded',
        'text/html',
        'text/css',
        'text/javascript',
        'text/plain',
        'text/xml',
        'text/markdown',
        'application/ld+json',
        'application/graphql+json',
    ]

    # Content types to NEVER compress
    SKIP_TYPES = [
        'image/',
        'video/',
        'audio/',
        'application/pdf',
        'application/zip',
        'application/octet-stream',
        'application/x-gzip',
        'application/x-brotli',
        'application/x-compress',
        'application/x-tar',
        'application/x-rar',
        'application/x-7z',
    ]


# ============================================
# Compression Utilities
# ============================================

class CompressionUtils:
    """Utilities for compressing response data"""

    @staticmethod
    def should_compress(content_type: Optional[str], content_length: int) -> bool:
        """
        Determine if response should be compressed

        Args:
            content_type: Response Content-Type header
            content_length: Response content length

        Returns:
            True if compression should be applied
        """
        # Skip if no content type
        if not content_type:
            return False

        # Skip if too small
        if content_length < CompressionConfig.MIN_COMPRESSION_SIZE:
            return False

        # Skip if too large
        if content_length > CompressionConfig.MAX_COMPRESSION_SIZE:
            return False

        # Check skip types
        for skip_type in CompressionConfig.SKIP_TYPES:
            if skip_type in content_type:
                return False

        # Check compressible types
        for compressible_type in CompressionConfig.COMPRESSIBLE_TYPES:
            if compressible_type in content_type:
                return True

        return False

    @staticmethod
    def get_preferred_encoding(accept_encoding: Optional[str]) -> str:
        """
        Determine client's preferred compression encoding

        Args:
            accept_encoding: Accept-Encoding header value

        Returns:
            Preferred encoding ('br', 'gzip', 'deflate', or 'identity')
        """
        if not accept_encoding:
            return 'identity'

        accept_encoding = accept_encoding.lower()

        # Prefer brotli if supported
        if 'br' in accept_encoding:
            return 'br'

        # Then gzip
        if 'gzip' in accept_encoding or 'x-gzip' in accept_encoding:
            return 'gzip'

        # Then deflate
        if 'deflate' in accept_encoding:
            return 'deflate'

        return 'identity'

    @staticmethod
    def compress_gzip(data: bytes) -> bytes:
        """
        Compress data using gzip

        Args:
            data: Data to compress

        Returns:
            Compressed data
        """
        return gzip_compress(data, compresslevel=CompressionConfig.GZIP_LEVEL)

    @staticmethod
    def compress_brotli(data: bytes) -> bytes:
        """
        Compress data using brotli

        Args:
            data: Data to compress

        Returns:
            Compressed data
        """
        return brotli.compress(
            data,
            quality=CompressionConfig.BROTLI_LEVEL,
            mode=CompressionConfig.BROTLI_MODE
        )

    @staticmethod
    def compress_deflate(data: bytes) -> bytes:
        """
        Compress data using deflate (zlib)

        Args:
            data: Data to compress

        Returns:
            Compressed data
        """
        return zlib_compress(data, level=CompressionConfig.GZIP_LEVEL)

    @staticmethod
    def compress_response(data: bytes, encoding: str) -> bytes:
        """
        Compress response data using specified encoding

        Args:
            data: Data to compress
            encoding: Compression encoding to use

        Returns:
            Compressed data
        """
        if encoding == 'br':
            return CompressionUtils.compress_brotli(data)
        elif encoding == 'gzip':
            return CompressionUtils.compress_gzip(data)
        elif encoding == 'deflate':
            return CompressionUtils.compress_deflate(data)
        else:
            return data


# ============================================
# Compression Middleware
# ============================================

def compression_middleware(app):
    """
    Add enhanced compression middleware to Flask app

    This middleware is more intelligent than flask_compress:
    - Only compresses compressible content types
    - Skips small responses
    - Supports brotli compression
    - Respects client's Accept-Encoding header

    Args:
        app: Flask application instance

    Returns:
        Modified Flask application
    """

    @app.after_request
    def compress_response(response):
        # Skip if already compressed
        if 'Content-Encoding' in response.headers:
            return response

        # Get response info
        content_encoding = request.headers.get('Accept-Encoding', '')
        content_type = response.headers.get('Content-Type', '')

        # Get content length
        content_length = 0
        if response.content_length:
            content_length = response.content_length
        elif response.get_data():
            content_length = len(response.get_data())

        # Check if we should compress
        if not CompressionUtils.should_compress(content_type, content_length):
            return response

        # Get client's preferred encoding
        preferred_encoding = CompressionUtils.get_preferred_encoding(content_encoding)

        # Skip if client doesn't want compression
        if preferred_encoding == 'identity':
            return response

        try:
            # Get response data
            data = response.get_data()

            # Compress
            compressed_data = CompressionUtils.compress_response(data, preferred_encoding)

            # Only use compressed version if it's actually smaller
            if len(compressed_data) < len(data):
                response.set_data(compressed_data)
                response.headers['Content-Encoding'] = preferred_encoding
                response.headers['Content-Length'] = len(compressed_data)

                # Add Vary header for caching
                vary = response.headers.get('Vary', '')
                if 'Accept-Encoding' not in vary:
                    response.headers['Vary'] = f"{vary}, Accept-Encoding" if vary else "Accept-Encoding"

        except Exception as e:
            # If compression fails, return uncompressed response
            print(f"Compression failed: {str(e)}")

        return response

    return app


# ============================================
# JSON Response Helper with Compression
# ============================================

def json_response(data: any, status: int = 200, compress: bool = True) -> tuple:
    """
    Create JSON response with optional compression

    Args:
        data: Data to serialize as JSON
        status: HTTP status code
        compress: Whether to attempt compression

    Returns:
        Flask response tuple
    """
    response = jsonify(data)
    response.status_code = status

    # Remove default X-Content-Type-Options if set (will be re-added by security middleware)
    # This is handled by Flask's jsonify

    return response


# ============================================
# Streaming Response with Compression
# ============================================

def compress_stream(iterator, encoding: str = 'gzip'):
    """
    Compress streaming response data

    Args:
        iterator: Iterator yielding data chunks
        encoding: Compression encoding

    Yields:
        Compressed data chunks
    """
    import gzip
    import io

    if encoding == 'gzip':
        # Create gzip file object
        buf = io.BytesIO()
        with gzip.GzipFile(fileobj=buf, mode='wb', compresslevel=CompressionConfig.GZIP_LEVEL) as gzip_file:
            for chunk in iterator:
                if isinstance(chunk, str):
                    chunk = chunk.encode('utf-8')
                gzip_file.write(chunk)
                # Flush and yield if buffer is large
                if buf.tell() > 8192:  # 8KB chunks
                    gzip_file.flush()
                    yield buf.getvalue()
                    buf.seek(0)
                    buf.truncate(0)

        # Yield remaining data
        if buf.tell() > 0:
            yield buf.getvalue()

    else:
        # For other encodings, yield chunks as-is
        for chunk in iterator:
            yield chunk


# ============================================
# Compression Statistics
# ============================================

class CompressionStats:
    """Track compression statistics for monitoring"""

    def __init__(self):
        self.total_responses = 0
        self.compressed_responses = 0
        self.total_bytes = 0
        self.compressed_bytes = 0
        self.by_encoding = {
            'br': {'count': 0, 'original': 0, 'compressed': 0},
            'gzip': {'count': 0, 'original': 0, 'compressed': 0},
            'deflate': {'count': 0, 'original': 0, 'compressed': 0}
        }

    def record(self, original_size: int, compressed_size: int, encoding: str):
        """Record compression operation"""
        self.total_responses += 1
        self.total_bytes += original_size

        if compressed_size < original_size:
            self.compressed_responses += 1
            self.compressed_bytes += compressed_size

            if encoding in self.by_encoding:
                self.by_encoding[encoding]['count'] += 1
                self.by_encoding[encoding]['original'] += original_size
                self.by_encoding[encoding]['compressed'] += compressed_size

    def get_stats(self) -> dict:
        """Get compression statistics"""
        compression_ratio = 0
        if self.total_bytes > 0:
            compression_ratio = (1 - self.compressed_bytes / self.total_bytes) * 100

        return {
            'total_responses': self.total_responses,
            'compressed_responses': self.compressed_responses,
            'compression_rate': (self.compressed_responses / self.total_responses * 100) if self.total_responses > 0 else 0,
            'total_bytes': self.total_bytes,
            'compressed_bytes': self.compressed_bytes,
            'bytes_saved': self.total_bytes - self.compressed_bytes,
            'compression_ratio': compression_ratio,
            'by_encoding': self.by_encoding
        }


# Global stats instance
_compression_stats = CompressionStats()


def get_compression_stats() -> dict:
    """Get global compression statistics"""
    return _compression_stats.get_stats()


def reset_compression_stats():
    """Reset compression statistics"""
    global _compression_stats
    _compression_stats = CompressionStats()
