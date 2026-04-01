"""
Phase 1 — LEXER
Tokenizes the input Python source file using Python's built-in `tokenize` module.
Extracts all tokens (identifiers, keywords, operators, literals, comments)
and tags each with its line number. Runs silently in the background.
"""

import tokenize
import io
import token as token_module
from dataclasses import dataclass, field
from typing import List


@dataclass
class Token:
    """Represents a single lexical token."""
    type: str           # Token type name (e.g., NAME, NUMBER, STRING, OP, COMMENT)
    value: str          # Actual text of the token
    line: int           # Source line number (1-indexed)
    col: int            # Column offset
    raw_type: int       # Raw integer type from tokenize module


@dataclass
class LexerResult:
    """Result produced by the Lexer phase."""
    tokens: List[Token] = field(default_factory=list)
    source_lines: List[str] = field(default_factory=list)
    total_lines: int = 0


def run_lexer(source_code: str) -> LexerResult:
    """
    Phase 1 entry point.
    Tokenizes the given Python source string.

    Args:
        source_code: Raw Python source as a string.

    Returns:
        LexerResult with all tokens and source line info.

    Raises:
        tokenize.TokenError: If tokenization fails (e.g., unclosed string).
    """
    result = LexerResult()
    result.source_lines = source_code.splitlines()
    result.total_lines = len(result.source_lines)

    tokens: List[Token] = []
    source_bytes = source_code.encode("utf-8")
    readline = io.BytesIO(source_bytes).readline

    try:
        for tok in tokenize.tokenize(readline):
            # Skip ENCODING, ENDMARKER, NEWLINE, NL, INDENT, DEDENT noise
            if tok.type in (
                tokenize.ENCODING,
                tokenize.ENDMARKER,
                tokenize.NEWLINE,
                tokenize.NL,
                tokenize.INDENT,
                tokenize.DEDENT,
            ):
                continue

            type_name = token_module.tok_name.get(tok.type, "UNKNOWN")
            t = Token(
                type=type_name,
                value=tok.string,
                line=tok.start[0],
                col=tok.start[1],
                raw_type=tok.type,
            )
            tokens.append(t)
    except tokenize.TokenError as e:
        raise tokenize.TokenError(f"Lexer error: {e}") from e

    result.tokens = tokens
    return result
