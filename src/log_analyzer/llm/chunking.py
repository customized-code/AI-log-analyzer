"""
Log chunking utilities for managing LLM token limits.

This module provides utilities for estimating token counts and splitting large
log datasets into manageable chunks that fit within LLM provider token limits.

Copyright 2025 Roy Kim - Customized Code
Licensed under the Apache License, Version 2.0
"""

from typing import List, Tuple, Optional
from dataclasses import dataclass
import logging

from ..core.types import LogEntry

logger = logging.getLogger(__name__)


@dataclass
class ChunkConfig:
    """Configuration for log chunking behavior."""

    max_tokens: int = 7000  # Leave buffer for response (GPT-4: 8K limit)
    chunk_overlap: int = 5  # Number of entries to overlap between chunks
    strategy: str = "sequential"  # sequential | severity_based (future)


class TokenEstimator:
    """
    Estimates token count for log entries using tiktoken.

    Provides accurate token estimation for OpenAI models by using the
    official tiktoken library. Falls back to character-based estimation
    if tiktoken is unavailable.
    """

    def __init__(self, model: str = "gpt-4") -> None:
        """
        Initialize token estimator for specified model.

        Args:
            model: OpenAI model name (e.g., "gpt-4", "gpt-3.5-turbo")
        """
        self.model = model
        self.encoding: Optional[object] = None

        try:
            import tiktoken

            self.encoding = tiktoken.encoding_for_model(model)
            logger.debug(f"Initialized tiktoken encoding for model: {model}")
        except ImportError:
            logger.warning(
                "tiktoken not available, falling back to character-based estimation"
            )
        except Exception as e:
            logger.warning(
                f"Failed to initialize tiktoken for model {model}: {e}. "
                "Falling back to character-based estimation."
            )

    def estimate_tokens(
        self, log_entries: List[LogEntry], system_prompt: str = "", user_prompt: str = ""
    ) -> int:
        """
        Estimate total tokens for log entries and prompts.

        Args:
            log_entries: List of log entries to estimate
            system_prompt: System prompt text
            user_prompt: User prompt text

        Returns:
            Estimated token count
        """
        # Format logs the same way as OpenAI provider
        formatted_logs = self._format_logs(log_entries)

        # Combine all text
        total_text = f"{system_prompt}\n{user_prompt}\n{formatted_logs}"

        if self.encoding is not None:
            # Use tiktoken for accurate counting
            try:
                return len(self.encoding.encode(total_text)) + 50  # Add overhead
            except Exception as e:
                logger.warning(f"tiktoken encoding failed: {e}, using character estimate")

        # Fallback: character-based estimation (conservative)
        # OpenAI models: ~1 token per 4 characters on average
        return len(total_text) // 3 + 50  # Conservative + overhead

    def _format_logs(self, entries: List[LogEntry]) -> str:
        """
        Format logs identically to OpenAI provider's _format_logs_for_llm.

        Args:
            entries: List of log entries

        Returns:
            Formatted string representation
        """
        if not entries:
            return "No logs provided"

        lines = []
        for entry in entries:
            timestamp_str = entry.timestamp.strftime("%Y-%m-%d %H:%M:%S")
            line = f"[{timestamp_str}] {entry.level.value} [{entry.source}] {entry.message}"

            # Add metadata if present
            if entry.metadata:
                metadata_str = ", ".join(f"{k}={v}" for k, v in entry.metadata.items())
                line += f" | {metadata_str}"

            lines.append(line)

        return "\n".join(lines)


class LogChunker:
    """
    Splits log entries into token-limit-aware chunks.

    Uses TokenEstimator to ensure each chunk fits within the configured
    maximum token limit. Supports overlap between chunks to maintain context.
    """

    def __init__(self, config: ChunkConfig, estimator: TokenEstimator) -> None:
        """
        Initialize log chunker.

        Args:
            config: Chunking configuration
            estimator: Token estimator instance
        """
        self.config = config
        self.estimator = estimator

    def chunk_entries(
        self, log_entries: List[LogEntry], system_prompt: str, user_prompt: str
    ) -> List[Tuple[List[LogEntry], int]]:
        """
        Split log entries into chunks that fit within token limit.

        Each chunk will be under max_tokens when combined with the provided prompts.
        Consecutive chunks will overlap by chunk_overlap entries to maintain context.

        Args:
            log_entries: List of log entries to chunk
            system_prompt: System prompt (counted in token estimation)
            user_prompt: User prompt (counted in token estimation)

        Returns:
            List of tuples: (chunk_entries, chunk_number)
            chunk_number starts from 1
        """
        # Handle empty input
        if not log_entries:
            return [([], 1)]

        # Check if chunking is needed
        total_tokens = self.estimator.estimate_tokens(
            log_entries, system_prompt, user_prompt
        )

        if total_tokens <= self.config.max_tokens:
            # No chunking needed
            logger.debug(
                f"No chunking needed: {total_tokens} tokens <= {self.config.max_tokens} limit"
            )
            return [(log_entries, 1)]

        # Chunking required
        logger.info(
            f"Chunking required: {total_tokens} tokens > {self.config.max_tokens} limit. "
            f"Processing {len(log_entries)} entries..."
        )

        chunks: List[Tuple[List[LogEntry], int]] = []
        current_chunk: List[LogEntry] = []
        chunk_num = 1

        for i, entry in enumerate(log_entries):
            # Try adding this entry to current chunk
            test_chunk = current_chunk + [entry]

            # Estimate tokens for this chunk
            chunk_tokens = self.estimator.estimate_tokens(
                test_chunk, system_prompt, user_prompt
            )

            if chunk_tokens > self.config.max_tokens and current_chunk:
                # Current chunk is full, save it
                chunks.append((current_chunk.copy(), chunk_num))
                logger.debug(
                    f"Chunk {chunk_num} created with {len(current_chunk)} entries "
                    f"(~{self.estimator.estimate_tokens(current_chunk, system_prompt, user_prompt)} tokens)"
                )
                chunk_num += 1

                # Start new chunk with overlap
                overlap_start = max(0, len(current_chunk) - self.config.chunk_overlap)
                current_chunk = current_chunk[overlap_start:] + [entry]
            else:
                # Entry fits, add it
                current_chunk = test_chunk

        # Add final chunk
        if current_chunk:
            chunks.append((current_chunk, chunk_num))
            logger.debug(
                f"Final chunk {chunk_num} created with {len(current_chunk)} entries"
            )

        logger.info(f"Created {len(chunks)} chunks from {len(log_entries)} log entries")

        return chunks
