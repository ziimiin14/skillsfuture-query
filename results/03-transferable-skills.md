# Template 3 — Transferable skills between economies

**NL template:** `Which [economy] skills are most transferable to [other economy]?`

## Input

> Which skills are most transferable between the Digital and Green economies?

```bash
curl -s localhost:8000/nl-query -H 'content-type: application/json' \
  -d '{"question":"Which skills are most transferable between the Digital and Green economies?"}'
```

## Output

**Answer (natural language):**

Based on the information provided, the skills with high transferability between the Digital and Green economies include:

**Digital Economy Skills:**
*   Python Programming
*   Data Analytics
*   SQL & Database Management
*   Generative AI
*   Prompt Engineering
*   AI Ethics & Governance
*   Agile Project Management
*   UI/UX Design
*   Product Management
*   Data Visualisation
*   Statistical Analysis

**Green Economy Skills:**
*   Sustainability Management
*   ESG Reporting

**Generated Cypher:**

```cypher
MATCH (s:Skill) WHERE s.economy IN ['Digital', 'Green'] AND s.transferability = 'High' RETURN s.name AS skill_name, s.economy AS economy, s.transferability AS transferability ORDER BY s.economy ASC LIMIT 20
```

**Rows returned (13):**

| skill_name | economy | transferability |
|---|---|---|
| Python Programming | Digital | High |
| Data Analytics | Digital | High |
| SQL & Database Management | Digital | High |
| Generative AI | Digital | High |
| Prompt Engineering | Digital | High |
| AI Ethics & Governance | Digital | High |
| Agile Project Management | Digital | High |
| UI/UX Design | Digital | High |
| Product Management | Digital | High |
| Data Visualisation | Digital | High |
| Statistical Analysis | Digital | High |
| Sustainability Management | Green | High |
| ESG Reporting | Green | High |

<details><summary>Full JSON response</summary>

```json
{
  "question": "Which skills are most transferable between the Digital and Green economies?",
  "cypher": "MATCH (s:Skill) WHERE s.economy IN ['Digital', 'Green'] AND s.transferability = 'High' RETURN s.name AS skill_name, s.economy AS economy, s.transferability AS transferability ORDER BY s.economy ASC LIMIT 20",
  "answer": "Based on the information provided, the skills with high transferability between the Digital and Green economies include:\n\n**Digital Economy Skills:**\n*   Python Programming\n*   Data Analytics\n*   SQL & Database Management\n*   Generative AI\n*   Prompt Engineering\n*   AI Ethics & Governance\n*   Agile Project Management\n*   UI/UX Design\n*   Product Management\n*   Data Visualisation\n*   Statistical Analysis\n\n**Green Economy Skills:**\n*   Sustainability Management\n*   ESG Reporting",
  "data": [
    {
      "skill_name": "Python Programming",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "Data Analytics",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "SQL & Database Management",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "Generative AI",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "Prompt Engineering",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "AI Ethics & Governance",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "Agile Project Management",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "UI/UX Design",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "Product Management",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "Data Visualisation",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "Statistical Analysis",
      "economy": "Digital",
      "transferability": "High"
    },
    {
      "skill_name": "Sustainability Management",
      "economy": "Green",
      "transferability": "High"
    },
    {
      "skill_name": "ESG Reporting",
      "economy": "Green",
      "transferability": "High"
    }
  ],
  "error": null
}
```
</details>
