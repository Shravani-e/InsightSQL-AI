from agents.planner_agent import QueryPlannerAgent
from agents.sql_agent import SQLGenerationAgent
from agents.models import QueryPlan

question = "which artist has the most tracks in the database"

planner = QueryPlannerAgent()
plan = planner.run(question, ["tracks", "artists", "genres"])
print("PLAN:")
print(plan)

sql_agent = SQLGenerationAgent()
sql = sql_agent.run(plan, "")
print("SQL:")
print(sql)
