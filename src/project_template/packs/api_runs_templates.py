"""Template text of the read-only run-status MCP tools for new projects (SPEC-007 R3.4).

Purpose:
    Added to the generated `entrypoints/mcp_server.py` so AI agents can read the progress and
    stuck flag of long jobs (`DATA_DIR/runs/runs.db`, SPEC-005) without parsing command output.
    The tools live in their own `register_run_tools()` so `build_mcp_server()` stays short.
    Kept apart from `api_templates.py` to keep both files small.
"""

# One line inside build_mcp_server(), next to the other registrations.
MCP_RUNS_CALL = "\n    register_run_tools(server, config)  # read-only job progress (SPEC-005)"

# A top-level function placed right before mcp_http_routes().
MCP_RUNS_FUNC = '''def register_run_tools(server: MCPServer[Any], config: AppConfig) -> None:
    """Add read-only tools for the progress of long jobs.

    Args:
        server: MCP server to register on.
        config: Settings; `config.runs_db` is `DATA_DIR/runs/runs.db`.
    """
    db = config.runs_db

    @server.tool()
    def list_runs(limit: int = 20) -> list[dict[str, Any]]:
        """Recent long-running jobs: progress, heartbeat and whether they look stuck (read only).

        Args:
            limit: How many runs, newest first.

        Returns:
            Run records (empty when nothing has run yet).
        """
        logger.info("mcp tool list_runs")
        return run_status.list_runs(db, limit) if db.exists() else []

    @server.tool()
    def get_run(run_id: str) -> dict[str, Any] | None:
        """One run by id, with its progress and stuck flag (read only).

        Args:
            run_id: Run id (the same id the logs carry).

        Returns:
            The run record, or None when it does not exist.
        """
        logger.info("mcp tool get_run")
        return run_status.get_run(db, run_id) if db.exists() else None


'''
