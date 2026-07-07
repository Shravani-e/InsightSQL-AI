from agents.schema_agent import SchemaAgent

question = "which artist has the most tracks in the database"
agent = SchemaAgent()
tables = agent.run(question)
print("TABLES:", tables)
