"""
Unit tests for LLM log chunking utilities.

Tests token estimation and log chunking functionality following strict TDD.

Copyright 2025 Roy Kim - Customized Code
Licensed under the Apache License, Version 2.0
"""

from datetime import datetime
from typing import List
import pytest

from src.log_analyzer.core.types import LogEntry, LogLevel
from src.log_analyzer.llm.chunking import (
    ChunkConfig,
    TokenEstimator,
    LogChunker,
)


# Test fixtures
@pytest.fixture
def sample_log_entry() -> LogEntry:
    """Create a single sample log entry."""
    return LogEntry(
        timestamp=datetime(2025, 1, 15, 10, 30, 0),
        level=LogLevel.INFO,
        message="Application started successfully",
        source="app.py",
        metadata={"pid": 1234, "user": "admin"}
    )


@pytest.fixture
def sample_log_entries() -> List[LogEntry]:
    """Create multiple sample log entries."""
    return [
        LogEntry(
            timestamp=datetime(2025, 1, 15, 10, 30, 0),
            level=LogLevel.INFO,
            message="Application started successfully",
            source="app.py",
            metadata={"pid": 1234}
        ),
        LogEntry(
            timestamp=datetime(2025, 1, 15, 10, 30, 5),
            level=LogLevel.WARNING,
            message="Connection timeout to database",
            source="db.py",
            metadata={"retry": 1}
        ),
        LogEntry(
            timestamp=datetime(2025, 1, 15, 10, 30, 10),
            level=LogLevel.ERROR,
            message="Failed to process request: null pointer exception",
            source="handler.py",
            metadata={"request_id": "abc123"}
        ),
    ]


@pytest.fixture
def long_log_entries() -> List[LogEntry]:
    """Create many log entries to test chunking."""
    entries = []
    base_time = datetime(2025, 1, 15, 10, 0, 0)
    for i in range(100):
        # Add i minutes to base time (not seconds, to avoid exceeding 59)
        from datetime import timedelta
        timestamp = base_time + timedelta(minutes=i)
        entries.append(
            LogEntry(
                timestamp=timestamp,
                level=LogLevel.INFO if i % 3 == 0 else LogLevel.ERROR,
                message=f"Log entry {i}: " + "x" * 200,  # Long message
                source=f"module_{i % 5}.py",
                metadata={"index": i}
            )
        )
    return entries


@pytest.fixture
def token_estimator() -> TokenEstimator:
    """Create a TokenEstimator instance."""
    return TokenEstimator(model="gpt-4")


@pytest.fixture
def chunk_config() -> ChunkConfig:
    """Create a ChunkConfig instance."""
    return ChunkConfig(
        max_tokens=1000,
        chunk_overlap=5,
        strategy="sequential"
    )


@pytest.fixture
def log_chunker(chunk_config: ChunkConfig, token_estimator: TokenEstimator) -> LogChunker:
    """Create a LogChunker instance."""
    return LogChunker(config=chunk_config, estimator=token_estimator)


# ============================================================================
# Test Suite 1.1: Token Estimation
# ============================================================================

class TestTokenEstimation:
    """Test token estimation for log entries."""

    def test_estimate_tokens_for_single_log_entry(
        self, token_estimator: TokenEstimator, sample_log_entry: LogEntry
    ):
        """Verify token estimation for a simple log entry."""
        # Arrange
        log_entries = [sample_log_entry]
        system_prompt = "You are a log analysis assistant."
        user_prompt = "Analyze these logs for errors."

        # Act
        token_count = token_estimator.estimate_tokens(
            log_entries, system_prompt, user_prompt
        )

        # Assert
        assert isinstance(token_count, int)
        assert token_count > 0
        # Rough estimate: prompts (~20 tokens) + log entry (~30 tokens) + overhead (50)
        assert 50 < token_count < 200, f"Expected 50-200 tokens, got {token_count}"

    def test_estimate_tokens_for_multiple_entries(
        self, token_estimator: TokenEstimator, sample_log_entries: List[LogEntry]
    ):
        """Verify token count increases with more entries."""
        # Arrange
        system_prompt = "You are a log analysis assistant."
        user_prompt = "Analyze these logs."

        # Act
        single_entry_tokens = token_estimator.estimate_tokens(
            [sample_log_entries[0]], system_prompt, user_prompt
        )
        three_entry_tokens = token_estimator.estimate_tokens(
            sample_log_entries, system_prompt, user_prompt
        )

        # Assert
        assert three_entry_tokens > single_entry_tokens
        # Three entries should have significantly more tokens
        assert three_entry_tokens > single_entry_tokens * 1.5

    def test_estimate_tokens_includes_system_prompt(
        self, token_estimator: TokenEstimator, sample_log_entry: LogEntry
    ):
        """Verify system prompt tokens are counted."""
        # Arrange
        log_entries = [sample_log_entry]
        short_prompt = "Analyze logs."
        long_prompt = "You are an expert log analysis assistant with deep knowledge of system administration, debugging, and root cause analysis. " * 5
        user_prompt = "Find errors."

        # Act
        short_tokens = token_estimator.estimate_tokens(
            log_entries, short_prompt, user_prompt
        )
        long_tokens = token_estimator.estimate_tokens(
            log_entries, long_prompt, user_prompt
        )

        # Assert
        assert long_tokens > short_tokens
        # Long system prompt should add significant tokens
        assert long_tokens > short_tokens * 2

    def test_estimate_tokens_includes_user_prompt(
        self, token_estimator: TokenEstimator, sample_log_entry: LogEntry
    ):
        """Verify user prompt tokens are counted."""
        # Arrange
        log_entries = [sample_log_entry]
        system_prompt = "You are a log analysis assistant."
        short_user_prompt = "Analyze."
        long_user_prompt = "Please analyze these logs in detail, identifying all errors, warnings, patterns, and anomalies. " * 5

        # Act
        short_tokens = token_estimator.estimate_tokens(
            log_entries, system_prompt, short_user_prompt
        )
        long_tokens = token_estimator.estimate_tokens(
            log_entries, system_prompt, long_user_prompt
        )

        # Assert
        assert long_tokens > short_tokens
        # Long user prompt should add significant tokens (at least 50% more)
        assert long_tokens > short_tokens * 1.5

    def test_estimate_tokens_accounts_for_metadata(
        self, token_estimator: TokenEstimator
    ):
        """Verify log metadata is included in token count."""
        # Arrange
        system_prompt = "Analyze logs."
        user_prompt = "Find errors."

        entry_without_metadata = LogEntry(
            timestamp=datetime(2025, 1, 15, 10, 30, 0),
            level=LogLevel.INFO,
            message="Simple log message",
            source="app.py",
            metadata={}
        )

        entry_with_metadata = LogEntry(
            timestamp=datetime(2025, 1, 15, 10, 30, 0),
            level=LogLevel.INFO,
            message="Simple log message",
            source="app.py",
            metadata={
                "pid": 1234,
                "user": "admin",
                "session_id": "abc123xyz789",
                "ip_address": "192.168.1.100",
                "request_duration_ms": 1250,
            }
        )

        # Act
        tokens_without_metadata = token_estimator.estimate_tokens(
            [entry_without_metadata], system_prompt, user_prompt
        )
        tokens_with_metadata = token_estimator.estimate_tokens(
            [entry_with_metadata], system_prompt, user_prompt
        )

        # Assert
        assert tokens_with_metadata > tokens_without_metadata
        # Metadata should add noticeable tokens
        assert tokens_with_metadata > tokens_without_metadata * 1.2

    def test_estimate_tokens_with_empty_prompts(
        self, token_estimator: TokenEstimator, sample_log_entry: LogEntry
    ):
        """Verify token estimation works with empty prompts."""
        # Arrange
        log_entries = [sample_log_entry]

        # Act
        token_count = token_estimator.estimate_tokens(
            log_entries, "", ""
        )

        # Assert
        assert isinstance(token_count, int)
        assert token_count > 0
        # Should still count log entry tokens + overhead
        assert token_count > 50

    def test_estimate_tokens_with_empty_log_entries(
        self, token_estimator: TokenEstimator
    ):
        """Verify token estimation handles empty log list."""
        # Arrange
        system_prompt = "Analyze logs."
        user_prompt = "Find errors."

        # Act
        token_count = token_estimator.estimate_tokens(
            [], system_prompt, user_prompt
        )

        # Assert
        assert isinstance(token_count, int)
        # Should still count prompt tokens + overhead
        assert token_count > 0


# ============================================================================
# Test Suite 1.2: Chunking Strategy
# ============================================================================

class TestLogChunking:
    """Test log chunking strategy and behavior."""

    def test_no_chunking_when_under_limit(
        self, log_chunker: LogChunker, sample_log_entries: List[LogEntry]
    ):
        """Small log sets should not be chunked."""
        # Arrange
        system_prompt = "Analyze logs."
        user_prompt = "Find errors."

        # Act
        chunks = log_chunker.chunk_entries(
            sample_log_entries, system_prompt, user_prompt
        )

        # Assert
        assert len(chunks) == 1
        assert chunks[0][0] == sample_log_entries  # Same entries
        assert chunks[0][1] == 1  # Chunk number 1

    def test_chunks_when_exceeds_limit(
        self, token_estimator: TokenEstimator, long_log_entries: List[LogEntry]
    ):
        """Large log sets should be split into chunks."""
        # Arrange
        small_chunk_config = ChunkConfig(
            max_tokens=500,  # Small limit to force chunking
            chunk_overlap=2,
            strategy="sequential"
        )
        chunker = LogChunker(config=small_chunk_config, estimator=token_estimator)
        system_prompt = "Analyze logs."
        user_prompt = "Find errors."

        # Act
        chunks = chunker.chunk_entries(
            long_log_entries, system_prompt, user_prompt
        )

        # Assert
        assert len(chunks) > 1, "Expected multiple chunks for long log entries"
        # Verify all chunks are returned
        total_entries = sum(len(chunk[0]) for chunk in chunks)
        # Should be >= original count due to overlap
        assert total_entries >= len(long_log_entries)

    def test_chunk_size_respects_token_limit(
        self, token_estimator: TokenEstimator, long_log_entries: List[LogEntry]
    ):
        """Each chunk must be under max_tokens."""
        # Arrange
        max_tokens = 800
        chunk_config = ChunkConfig(
            max_tokens=max_tokens,
            chunk_overlap=2,
            strategy="sequential"
        )
        chunker = LogChunker(config=chunk_config, estimator=token_estimator)
        system_prompt = "Analyze logs."
        user_prompt = "Find errors."

        # Act
        chunks = chunker.chunk_entries(
            long_log_entries, system_prompt, user_prompt
        )

        # Assert
        for chunk_entries, chunk_num in chunks:
            chunk_tokens = token_estimator.estimate_tokens(
                chunk_entries, system_prompt, user_prompt
            )
            assert chunk_tokens <= max_tokens, (
                f"Chunk {chunk_num} has {chunk_tokens} tokens, "
                f"exceeds limit of {max_tokens}"
            )

    def test_chunk_overlap_preserves_context(
        self, token_estimator: TokenEstimator, long_log_entries: List[LogEntry]
    ):
        """Chunks should overlap by configured amount."""
        # Arrange
        overlap = 3
        chunk_config = ChunkConfig(
            max_tokens=500,
            chunk_overlap=overlap,
            strategy="sequential"
        )
        chunker = LogChunker(config=chunk_config, estimator=token_estimator)
        system_prompt = "Analyze."
        user_prompt = "Find errors."

        # Act
        chunks = chunker.chunk_entries(
            long_log_entries, system_prompt, user_prompt
        )

        # Assert
        if len(chunks) > 1:
            # Check that consecutive chunks overlap
            for i in range(len(chunks) - 1):
                chunk1_entries = chunks[i][0]
                chunk2_entries = chunks[i + 1][0]

                # Last entries of chunk1 should match first entries of chunk2
                chunk1_tail = chunk1_entries[-overlap:]
                chunk2_head = chunk2_entries[:overlap]

                # At least some overlap should exist (may be less than overlap if chunk1 is small)
                overlap_size = min(len(chunk1_tail), len(chunk2_head))
                if overlap_size > 0:
                    assert chunk1_tail[-overlap_size:] == chunk2_head[:overlap_size], (
                        f"Chunks {i+1} and {i+2} don't have proper overlap"
                    )

    def test_chronological_ordering_maintained(
        self, log_chunker: LogChunker, long_log_entries: List[LogEntry]
    ):
        """Chunks should maintain time-based ordering."""
        # Arrange
        system_prompt = "Analyze."
        user_prompt = "Find errors."

        # Act
        chunks = log_chunker.chunk_entries(
            long_log_entries, system_prompt, user_prompt
        )

        # Assert
        for chunk_entries, chunk_num in chunks:
            # Verify timestamps are in order within each chunk
            timestamps = [entry.timestamp for entry in chunk_entries]
            assert timestamps == sorted(timestamps), (
                f"Chunk {chunk_num} has entries out of chronological order"
            )

        # Verify chunks themselves maintain chronological progression
        # Note: chunks overlap, so we check that the first NON-OVERLAPPING entry
        # of the next chunk comes after entries in the current chunk
        if len(chunks) > 1:
            for i in range(len(chunks) - 1):
                current_chunk_entries = chunks[i][0]
                next_chunk_entries = chunks[i + 1][0]

                # The non-overlapping portion of next chunk should come after current chunk
                # We know chunks overlap, so skip the overlapping part
                overlap_size = min(log_chunker.config.chunk_overlap, len(current_chunk_entries))
                if len(next_chunk_entries) > overlap_size:
                    # First non-overlapping entry in next chunk
                    first_new_timestamp = next_chunk_entries[overlap_size].timestamp
                    # Should be >= last entry of current chunk
                    last_current_timestamp = current_chunk_entries[-1].timestamp
                    assert first_new_timestamp >= last_current_timestamp, (
                        f"Chunk {i+2} has non-overlapping entries before chunk {i+1}"
                    )

    def test_chunk_numbers_are_sequential(
        self, token_estimator: TokenEstimator, long_log_entries: List[LogEntry]
    ):
        """Chunk numbers should be sequential starting from 1."""
        # Arrange
        chunk_config = ChunkConfig(max_tokens=500, chunk_overlap=2)
        chunker = LogChunker(config=chunk_config, estimator=token_estimator)
        system_prompt = "Analyze."
        user_prompt = "Find errors."

        # Act
        chunks = chunker.chunk_entries(
            long_log_entries, system_prompt, user_prompt
        )

        # Assert
        chunk_numbers = [chunk[1] for chunk in chunks]
        expected_numbers = list(range(1, len(chunks) + 1))
        assert chunk_numbers == expected_numbers, (
            f"Expected chunk numbers {expected_numbers}, got {chunk_numbers}"
        )

    def test_empty_log_entries_returns_empty_chunks(
        self, log_chunker: LogChunker
    ):
        """Empty log entries should return empty result."""
        # Arrange
        system_prompt = "Analyze."
        user_prompt = "Find errors."

        # Act
        chunks = log_chunker.chunk_entries(
            [], system_prompt, user_prompt
        )

        # Assert
        assert len(chunks) == 1
        assert len(chunks[0][0]) == 0
        assert chunks[0][1] == 1


# ============================================================================
# Test Suite 1.3: Multi-Chunk Analysis
# ============================================================================

class TestChunkedAnalysis:
    """Test multi-chunk analysis behavior (integration with providers)."""

    def test_chunk_config_dataclass_defaults(self):
        """Verify ChunkConfig has correct default values."""
        # Act
        config = ChunkConfig()

        # Assert
        assert config.max_tokens == 7000
        assert config.chunk_overlap == 5
        assert config.strategy == "sequential"

    def test_chunk_config_custom_values(self):
        """Verify ChunkConfig accepts custom values."""
        # Act
        config = ChunkConfig(
            max_tokens=10000,
            chunk_overlap=10,
            strategy="severity_based"
        )

        # Assert
        assert config.max_tokens == 10000
        assert config.chunk_overlap == 10
        assert config.strategy == "severity_based"

    def test_token_estimator_initialization(self):
        """Verify TokenEstimator initializes correctly."""
        # Act
        estimator = TokenEstimator(model="gpt-4")

        # Assert
        assert estimator is not None
        assert hasattr(estimator, 'encoding')

    def test_log_chunker_initialization(
        self, chunk_config: ChunkConfig, token_estimator: TokenEstimator
    ):
        """Verify LogChunker initializes correctly."""
        # Act
        chunker = LogChunker(config=chunk_config, estimator=token_estimator)

        # Assert
        assert chunker.config == chunk_config
        assert chunker.estimator == token_estimator

    def test_chunker_handles_single_large_entry(
        self, token_estimator: TokenEstimator
    ):
        """Verify chunker handles case where single entry exceeds limit."""
        # Arrange
        very_large_entry = LogEntry(
            timestamp=datetime(2025, 1, 15, 10, 30, 0),
            level=LogLevel.ERROR,
            message="ERROR: " + "x" * 10000,  # Very long message
            source="app.py",
            metadata={"huge": "data" * 1000}
        )
        small_config = ChunkConfig(max_tokens=100, chunk_overlap=1)
        chunker = LogChunker(config=small_config, estimator=token_estimator)
        system_prompt = "Analyze."
        user_prompt = "Find errors."

        # Act
        chunks = chunker.chunk_entries(
            [very_large_entry], system_prompt, user_prompt
        )

        # Assert
        # Should still return the entry even if it exceeds limit
        # (Truncation is handled at provider level)
        assert len(chunks) >= 1
        assert very_large_entry in chunks[0][0]
