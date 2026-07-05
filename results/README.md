# Part C — Natural Language Query Examples

Live outputs from `POST /nl-query` (Gemini text-to-Cypher pipeline), run against
the running API at `localhost:8000`. These 3 examples cover the **3 required
Part C templates**.

| # | Template | Example question | File |
|---|----------|------------------|------|
| 1 | Skills for a role | "What skills does a Data Scientist need?" | [01-skills-for-role.md](01-skills-for-role.md) |
| 2 | Fastest path to a role | "I know Python and SQL. What is the fastest path to becoming an AI Engineer?" | [02-fastest-path.md](02-fastest-path.md) |
| 3 | Transferable skills between economies | "Which skills are most transferable between the Digital and Green economies?" | [03-transferable-skills.md](03-transferable-skills.md) |

Each `.md` shows the **input** (question + curl) and **output** (natural-language
answer, the LLM-generated Cypher, and the rows it returned). The raw API
responses are saved alongside as `*.response.json`.

> Reproduce: start the API (`uv run uvicorn app.main:app`) with a `GEMINI_API_KEY`
> configured, then run the curl command in any example file.
