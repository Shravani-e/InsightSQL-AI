"""Quick test for casual placement queries."""
from agents.planner_agent import QueryPlannerAgent
from agents.sql_agent import SQLGenerationAgent

p = QueryPlannerAgent()
s = SQLGenerationAgent()
tables = ["students", "placements", "companies"]

queries = [
    "lowest placement branch",
    "highest placement branch",
    "best branch for placements",
    "average package by branch",
    "Which branch had the lowest average placement package?",
]

for q in queries:
    plan = p.run(q, tables)
    sql = s._fallback_sql(plan)
    print(f"Q: {q}")
    print(f"  ORDER: {plan.order_by}  LIMIT: {plan.limit}")
    print(f"  SQL: {sql[:90]}...")
    print()
