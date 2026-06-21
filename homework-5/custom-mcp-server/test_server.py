import asyncio
from fastmcp import Client

from server import mcp, get_words


def test_get_words_default() -> None:
    """Test get_words with default word count (30)."""
    result = get_words()
    assert len(result.split()) == 30


def test_get_words_custom() -> None:
    """Test get_words with custom word count (5)."""
    result = get_words(5)
    assert len(result.split()) == 5


def test_get_words_overflow() -> None:
    """Test get_words with overflow (1000 words exceeds 108 available)."""
    result = get_words(1000)
    assert len(result.split()) == 108


def _text(res) -> str:
    """Extract text from a response object.

    Handles both tool results (with .data) and resource results (list with [0].text).
    """
    if hasattr(res, "data"):
        return res.data
    elif isinstance(res, list) and len(res) > 0 and hasattr(res[0], "text"):
        return res[0].text
    else:
        raise ValueError(f"Cannot extract text from {type(res)}")


def test_read_tool_default() -> None:
    """Test read tool with default word count (30)."""

    async def run():
        async with Client(mcp) as client:
            result = await client.call_tool("read", {})
            text = _text(result)
            assert len(text.split()) == 30

    asyncio.run(run())


def test_read_tool_custom() -> None:
    """Test read tool with custom word count (7)."""

    async def run():
        async with Client(mcp) as client:
            result = await client.call_tool("read", {"word_count": 7})
            text = _text(result)
            assert len(text.split()) == 7

    asyncio.run(run())


def test_resource_static() -> None:
    """Test static resource (lorem://ipsum)."""

    async def run():
        async with Client(mcp) as client:
            result = await client.read_resource("lorem://ipsum")
            text = _text(result)
            assert len(text.split()) == 30

    asyncio.run(run())


def test_resource_template() -> None:
    """Test templated resource (lorem://ipsum/{word_count})."""

    async def run():
        async with Client(mcp) as client:
            result = await client.read_resource("lorem://ipsum/10")
            text = _text(result)
            assert len(text.split()) == 10

    asyncio.run(run())
