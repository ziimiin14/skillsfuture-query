# Template 2 — Fastest path to a role

**NL template:** `I know [skill list]. What's the fastest path to [target role]?`

## Input

> I know Python and SQL. What is the fastest path to becoming an AI Engineer?

```bash
curl -s localhost:8000/nl-query -H 'content-type: application/json' \
  -d '{"question":"I know Python and SQL. What is the fastest path to becoming an AI Engineer?"}'
```

## Output

**Answer (natural language):**

Since you already have a foundation in Python and SQL, you are well-positioned to start your journey toward becoming an AI Engineer. 

To take the fastest path, you should focus on these four core areas, all of which are considered foundational entry points:

*   **Machine Learning**
*   **Generative AI**
*   **MLOps**
*   **Deep Learning**

You can choose any of these to begin your specialization, as they are all equally accessible starting points for your transition into the field.

**Generated Cypher:**

```cypher
MATCH (target:JobRole {name: 'AI / Machine Learning Engineer'}) MATCH (s:Skill) WHERE s.name IN ['Python Programming', 'SQL & Database Management'] MATCH (s)-[:PREREQUISITE_OF*1..]->(path:Skill)-[:REQUIRED_BY]->(target) RETURN path.name AS Skill, count(*) AS PathDepth ORDER BY PathDepth ASC LIMIT 5
```

**Rows returned (4):**

| Skill | PathDepth |
|---|---|
| Machine Learning | 1 |
| Generative AI | 1 |
| MLOps | 1 |
| Deep Learning | 1 |

<details><summary>Full JSON response</summary>

```json
{
  "question": "I know Python and SQL. What is the fastest path to becoming an AI Engineer?",
  "cypher": "MATCH (target:JobRole {name: 'AI / Machine Learning Engineer'}) MATCH (s:Skill) WHERE s.name IN ['Python Programming', 'SQL & Database Management'] MATCH (s)-[:PREREQUISITE_OF*1..]->(path:Skill)-[:REQUIRED_BY]->(target) RETURN path.name AS Skill, count(*) AS PathDepth ORDER BY PathDepth ASC LIMIT 5",
  "answer": "Since you already have a foundation in Python and SQL, you are well-positioned to start your journey toward becoming an AI Engineer. \n\nTo take the fastest path, you should focus on these four core areas, all of which are considered foundational entry points:\n\n*   **Machine Learning**\n*   **Generative AI**\n*   **MLOps**\n*   **Deep Learning**\n\nYou can choose any of these to begin your specialization, as they are all equally accessible starting points for your transition into the field.",
  "data": [
    {
      "Skill": "Machine Learning",
      "PathDepth": 1
    },
    {
      "Skill": "Generative AI",
      "PathDepth": 1
    },
    {
      "Skill": "MLOps",
      "PathDepth": 1
    },
    {
      "Skill": "Deep Learning",
      "PathDepth": 1
    }
  ],
  "error": null
}
```
</details>
