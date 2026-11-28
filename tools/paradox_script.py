"""Small, lossless-span reader for the Clausewitz/Jomini text used by this mod.

This is a structural reader, not Victoria 3's parser or a scope/type checker.
It preserves repeated keys, bare list items, quoted strings, and operators.
Only the Python standard library is required. No game scripts are executed.
"""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import Iterator


class ParseError(ValueError):
    pass


@dataclass(frozen=True)
class Token:
    text: str
    start: int
    end: int
    line: int
    kind: str

    @property
    def value(self) -> str:
        if self.kind == "string":
            return self.text[1:-1].replace('\\"', '"').replace("\\\\", "\\")
        return self.text


@dataclass
class Node:
    key: str | None
    op: str | None
    value: str | list["Node"]
    start: int
    end: int
    line: int

    @property
    def children(self) -> list["Node"]:
        return self.value if isinstance(self.value, list) else []

    @property
    def scalar(self) -> str | None:
        return self.value if isinstance(self.value, str) else None

    @property
    def is_block(self) -> bool:
        return isinstance(self.value, list)

    def all(self, key: str) -> list["Node"]:
        return [child for child in self.children if child.key == key]

    def first(self, key: str) -> "Node | None":
        return next((child for child in self.children if child.key == key), None)

    def get(self, key: str, default: str | None = None) -> str | None:
        child = self.first(key)
        return child.scalar if child is not None else default


OPERATORS = ("?=", ">=", "<=", "!=", "==", "+=", "-=", "=", ">", "<")


def tokenize(text: str) -> list[Token]:
    result: list[Token] = []
    i, line = 0, 1
    while i < len(text):
        char = text[i]
        if char.isspace() or char == "\ufeff":
            line += char == "\n"
            i += 1
            continue
        if char == "#":
            end = text.find("\n", i)
            i = len(text) if end < 0 else end
            continue
        start, start_line = i, line
        if char == '"':
            i += 1
            while i < len(text):
                if text[i] == "\\":
                    if i + 1 >= len(text):
                        raise ParseError(f"line {start_line}: unfinished string escape")
                    line += text[i + 1] == "\n"
                    i += 2
                elif text[i] == '"':
                    i += 1
                    break
                else:
                    line += text[i] == "\n"
                    i += 1
            else:
                raise ParseError(f"line {start_line}: unterminated quoted string")
            result.append(Token(text[start:i], start, i, start_line, "string"))
            continue
        if char in "{}":
            result.append(Token(char, i, i + 1, line, "brace"))
            i += 1
            continue
        operator = next((op for op in OPERATORS if text.startswith(op, i)), None)
        if operator:
            i += len(operator)
            result.append(Token(operator, start, i, line, "operator"))
            continue
        while i < len(text):
            if text[i].isspace() or text[i] in '{}#"\ufeff':
                break
            if any(text.startswith(op, i) for op in OPERATORS):
                break
            i += 1
        if i == start:
            raise ParseError(f"line {line}: unexpected character {text[i]!r}")
        result.append(Token(text[start:i], start, i, line, "atom"))
    return result


def parse(text: str) -> list[Node]:
    tokens = tokenize(text)
    pos = 0

    def sequence(opening: Token | None = None) -> tuple[list[Node], int]:
        nonlocal pos
        nodes: list[Node] = []
        while pos < len(tokens):
            token = tokens[pos]
            if token.text == "}":
                if opening is None:
                    raise ParseError(f"line {token.line}: unexpected closing brace")
                pos += 1
                return nodes, token.end
            if token.kind == "operator":
                raise ParseError(f"line {token.line}: operator without a key")
            if token.text == "{":
                pos += 1
                children, end = sequence(token)
                nodes.append(Node(None, None, children, token.start, end, token.line))
                continue
            pos += 1
            if pos < len(tokens) and tokens[pos].kind == "operator":
                operator = tokens[pos].text
                pos += 1
                if pos >= len(tokens) or tokens[pos].text == "}":
                    raise ParseError(f"line {token.line}: missing value for {token.value}")
                value = tokens[pos]
                if value.kind == "operator":
                    raise ParseError(f"line {value.line}: unexpected operator in value")
                pos += 1
                if value.text == "{":
                    children, end = sequence(value)
                    nodes.append(Node(token.value, operator, children, token.start, end, token.line))
                else:
                    nodes.append(Node(token.value, operator, value.value, token.start, value.end, token.line))
            else:
                nodes.append(Node(None, None, token.value, token.start, token.end, token.line))
        if opening is not None:
            raise ParseError(f"line {opening.line}: unclosed block")
        return nodes, len(text)

    return sequence()[0]


def read(path: Path) -> list[Node]:
    return parse(path.read_text(encoding="utf-8-sig"))


def walk(nodes: list[Node]) -> Iterator[Node]:
    for node in nodes:
        yield node
        yield from walk(node.children)


def canonical(node: Node) -> tuple:
    """Whitespace/comment-independent, order-preserving representation."""
    value = tuple(canonical(child) for child in node.children) if node.is_block else node.scalar
    return node.key, node.op, value


def object_key(key: str) -> str:
    return key.split(":", 1)[1] if key.split(":", 1)[0] in {
        "INJECT", "REPLACE", "TRY_INJECT", "TRY_REPLACE", "INJECT_OR_CREATE", "REPLACE_OR_CREATE"
    } else key
