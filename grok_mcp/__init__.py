"""Grok Token Manager — MCP server for batch token management on grok2api."""

import json

from fastmcp import FastMCP

from .grok_handler import GrokHandler

mcp = FastMCP("Grok Token Manager")
handler = GrokHandler()


@mcp.tool()
def batch_add_tokens(tokens: list[str], pool_name: str = "ssoBasic") -> str:
    """Batch add tokens to a specific pool.

    Args:
        tokens: List of token strings to add.
        pool_name: Target pool name (default: ssoBasic).

    Returns:
        JSON with added/skipped counts.
    """
    try:
        result = handler.batch_add(tokens, pool_name)
        return json.dumps({"status": "success", **result})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


@mcp.tool()
def batch_delete_tokens(tokens: list[str]) -> str:
    """Batch delete tokens from all pools.

    Args:
        tokens: List of token strings to remove.

    Returns:
        JSON with deleted/not_found counts.
    """
    try:
        result = handler.batch_delete(tokens)
        return json.dumps({"status": "success", **result})
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


@mcp.tool()
def enable_nsfw(tokens: list[str] | None = None) -> str:
    """Enable NSFW for specified tokens, or all tokens if list is empty/None.

    Args:
        tokens: List of token strings. Empty or None = enable for all tokens.

    Returns:
        JSON with total/ok/fail counts.
    """
    try:
        result = handler.enable_nsfw(tokens if tokens else None)
        summary = result.get("summary", {})
        return json.dumps({
            "status": "success",
            "total": summary.get("total", 0),
            "ok": summary.get("ok", 0),
            "fail": summary.get("fail", 0),
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})


@mcp.tool()
def list_tokens(pool_name: str = "") -> str:
    """List tokens in a specific pool, or all pools if pool_name is empty.

    Args:
        pool_name: Pool name to list. Empty string = list all pools.

    Returns:
        JSON with token data and statistics.
    """
    try:
        data = handler.get_tokens()

        if pool_name:
            pool = data.get(pool_name, [])
            return json.dumps({
                "status": "success",
                "pool": pool_name,
                "count": len(pool),
                "tokens": pool,
            })

        # Summarize all pools
        summary = {}
        total = 0
        for name, pool_list in data.items():
            count = len(pool_list)
            active = sum(1 for t in pool_list if t.get("status") == "active")
            summary[name] = {"total": count, "active": active}
            total += count

        return json.dumps({
            "status": "success",
            "total_tokens": total,
            "pools": summary,
            "data": data,
        })
    except Exception as e:
        return json.dumps({"status": "error", "message": str(e)})
