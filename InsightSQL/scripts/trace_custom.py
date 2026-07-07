from agents.orchestrator import InsightSQLOrchestrator
from utils.sample_db import SampleDatabaseClient

client = SampleDatabaseClient()
orchestrator = InsightSQLOrchestrator(db_client=client)

question = "what is the longest track?"
try:
    response = orchestrator.analyze(question)
    print("SQL:", response.result.sql)
    print("ROWS:", response.result.rows)
except Exception as e:
    print("ERROR:", e)
