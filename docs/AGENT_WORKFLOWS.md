# Agent Workflows (LangGraph)

AgentFlow AI implements a stateful `StateGraph(AgentFlowState)` in `apps/backend/app/graph/workflow.py`.

## Specialized Agents

1. **Planner Agent**: Parses natural language goals into 2–4 ordered steps with dependencies and target specialist agents.
2. **Supervisor Agent**: Enforces `MAX_WORKFLOW_STEPS`, inspects the next pending step, triggers human approval gates when `requires_approval=True`, and routes conditionally.
3. **Research Agent**: Invokes Tavily Web Search (`web_search`), extracts snippets, and preserves all source titles and URLs.
4. **Document Agent**: Queries user-isolated ChromaDB chunks (`user_documents`) for uploaded PDF, TXT, and DOCX files.
5. **Analysis Agent**: Synthesizes research + document evidence using Gemini and safe `asteval` math calculations.
6. **Report Agent**: Compiles structured report sections and generates downloadable PDFs via ReportLab.

## Conditional Routing & Checkpointing

Every request is routed only through the agents required by the plan. Workflow state is checkpointed via LangGraph checkpointers, enabling pause/resume on `human_approval` nodes.
