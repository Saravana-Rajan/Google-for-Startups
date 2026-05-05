# mcp-servers/

Custom Model Context Protocol (MCP) servers that HireJays agents talk to. Examples
include a Naukri sourcing server (wraps the Naukri RSS / Apify scraper into a
tool surface) and an asset-inventory server (wraps the internal laptop / accounts
database). Each MCP server lives in its own subfolder with its own entrypoint and
manifest, and is registered with the relevant ADK agents at startup.
