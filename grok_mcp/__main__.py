"""CLI entry point for grok-import-mcp."""


def main():
    from . import mcp
    mcp.run()


if __name__ == "__main__":
    main()
