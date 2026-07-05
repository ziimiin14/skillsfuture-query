# Template 1 — Skills for a role

**NL template:** `What skills do I need to become a [target role]?`

## Input

> What skills does a Data Scientist need?

```bash
curl -s localhost:8000/nl-query -H 'content-type: application/json' \
  -d '{"question":"What skills does a Data Scientist need?"}'
```

## Output

**Answer (natural language):**

To be a Data Scientist, you will need to develop a variety of skills across the digital economy. 

For your foundation, you should focus on:
*   **SQL & Database Management**
*   **Python Programming**
*   **Statistical Analysis**
*   **Data Visualisation**
*   **Data Analytics**

Additionally, you will need to progress to an intermediate level in **Machine Learning**.

**Generated Cypher:**

```cypher
MATCH (s:Skill)-[:REQUIRED_BY]->(r:JobRole {name: 'Data Scientist'}) RETURN s.name AS skill_name, s.difficulty AS difficulty, s.economy AS economy
```

**Rows returned (6):**

| skill_name | difficulty | economy |
|---|---|---|
| SQL & Database Management | Foundation | Digital |
| Python Programming | Foundation | Digital |
| Machine Learning | Intermediate | Digital |
| Statistical Analysis | Foundation | Digital |
| Data Visualisation | Foundation | Digital |
| Data Analytics | Foundation | Digital |

<details><summary>Full JSON response</summary>

```json
{
  "question": "What skills does a Data Scientist need?",
  "cypher": "MATCH (s:Skill)-[:REQUIRED_BY]->(r:JobRole {name: 'Data Scientist'}) RETURN s.name AS skill_name, s.difficulty AS difficulty, s.economy AS economy",
  "answer": "To be a Data Scientist, you will need to develop a variety of skills across the digital economy. \n\nFor your foundation, you should focus on:\n*   **SQL & Database Management**\n*   **Python Programming**\n*   **Statistical Analysis**\n*   **Data Visualisation**\n*   **Data Analytics**\n\nAdditionally, you will need to progress to an intermediate level in **Machine Learning**.",
  "data": [
    {
      "skill_name": "SQL & Database Management",
      "difficulty": "Foundation",
      "economy": "Digital"
    },
    {
      "skill_name": "Python Programming",
      "difficulty": "Foundation",
      "economy": "Digital"
    },
    {
      "skill_name": "Machine Learning",
      "difficulty": "Intermediate",
      "economy": "Digital"
    },
    {
      "skill_name": "Statistical Analysis",
      "difficulty": "Foundation",
      "economy": "Digital"
    },
    {
      "skill_name": "Data Visualisation",
      "difficulty": "Foundation",
      "economy": "Digital"
    },
    {
      "skill_name": "Data Analytics",
      "difficulty": "Foundation",
      "economy": "Digital"
    }
  ],
  "error": null
}
```
</details>
