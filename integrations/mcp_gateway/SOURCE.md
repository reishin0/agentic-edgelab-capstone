# MCP Gateway provenance

Reishin owns **Advanced MCP**, the original gateway implementation from which
this integration was adapted. The upstream Git commit is
`edaf21bafcc3178460408867a16d625e164cb711` (`edaf21b`, “Add durable workflows
with approval and restart-safe resume”). The upstream checkout has no configured
remote or verified public repository URL. The publicly viewable copy is in the
[Agentic EdgeLab capstone repository](https://github.com/reishin0/agentic-edgelab-capstone/tree/main/integrations/mcp_gateway).

The pinned upstream commit contains no published license terms. Reishin
publishes this bundled copy under the [proprietary project license](LICENSE).
The gateway was inspired by a Spotify engineering talk about MCP infrastructure.
The implementation is original. Installed dependencies retain their own licenses.

| File | EdgeLab changes |
| --- | --- |
| [`code_mode.py`](src/mcp_gateway/code_mode.py) | Forwards the durable approval flag to the gateway and uses the bundled QuickJS runtime setup. |
| [`config.py`](src/mcp_gateway/config.py) | Requires a durable-only write to map to a declared read-only receipt tool. |
| [`durable.py`](src/mcp_gateway/durable.py) | Verifies the canonical backend receipt before reconciling an uncertain save and records a verified refusal as `not_saved`. |
| [`gateway.py`](src/mcp_gateway/gateway.py) | Enforces exact durable approval, validates structured receipts, and distinguishes a verified backend refusal from an uncertain save. |

The report profile serves approved synthetic evidence through read-only tools.
The draft profile can save a synthetic draft after authenticated approval. Both
profiles listen on loopback and take credentials from the operator's
environment. Install the gateway in editable mode and pass the desired profile
path so durable workflows can bind the source, QuickJS runner, and lockfiles.
