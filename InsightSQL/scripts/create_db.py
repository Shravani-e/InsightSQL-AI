import sqlalchemy

# Connect to default postgres database to create the new one
engine = sqlalchemy.create_engine("postgresql+psycopg2://postgres:postgres@localhost:5432/postgres")
with engine.connect() as conn:
    conn.execute(sqlalchemy.text("COMMIT")) # Need to close the transaction to run CREATE DATABASE
    try:
        conn.execute(sqlalchemy.text("CREATE DATABASE insightsql"))
        print("Database 'insightsql' created successfully!")
    except Exception as e:
        if "already exists" in str(e):
            print("Database 'insightsql' already exists.")
        else:
            print("Failed to create database:", e)
