from fastmcp import FastMCP
from pathlib import Path

mcp = FastMCP(name="lorem-ipsum")

LOREM_PATH = Path(__file__).resolve().parent / "lorem-ipsum.md"
DEFAULT_WORD_COUNT = 30


def get_words(word_count: int = DEFAULT_WORD_COUNT) -> str:
    """Return the first word_count words from lorem-ipsum.md."""
    word_count = int(word_count)
    if word_count < 0:
        word_count = 0

    with open(LOREM_PATH, "r", encoding="utf-8") as f:
        content = f.read()

    words = content.split()
    return " ".join(words[:word_count])


@mcp.resource("lorem://ipsum")
def read_static_resource() -> str:
    """Return the first 30 words from lorem-ipsum.md."""
    return get_words()


@mcp.resource("lorem://ipsum/{word_count}")
def read_templated_resource(word_count: int) -> str:
    """Return the first word_count words from lorem-ipsum.md."""
    return get_words(word_count)


@mcp.tool()
def read(word_count: int = DEFAULT_WORD_COUNT) -> str:
    """Return the first `word_count` words from lorem-ipsum.md (default 30)."""
    return get_words(word_count)


if __name__ == "__main__":
    mcp.run()
