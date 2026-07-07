"""Quick test: verify different queries get different recommendations."""
import pandas as pd
from agents.recommendation_agent import RecommendationAgent

agent = RecommendationAgent()

# Test 1: Spotify genre popularity
df1 = pd.DataFrame({"genre_name": ["indian", "anime", "pop"], "avg_popularity": [61.7, 60.3, 45.0]})
r1 = agent.run(df1, "top genres by popularity", "Indian leads", ["tracks", "genres"])

# Test 2: Spotify artist track count
df2 = pd.DataFrame({"artist_name": ["Ella Fitzgerald"], "track_count": [15]})
r2 = agent.run(df2, "which artist has most tracks", "Ella leads", ["tracks", "artists"])

# Test 3: Placement lowest branch
df3 = pd.DataFrame({"branch": ["ME"], "average_package": [8.50]})
r3 = agent.run(df3, "lowest placement branch", "ME has lowest", ["students", "placements", "companies"])

# Test 4: Placement top recruiters
df4 = pd.DataFrame({"company_name": ["Google", "Microsoft"], "hire_count": [15, 12]})
r4 = agent.run(df4, "top recruiters", "Google leads", ["placements", "companies"])

for i, r in enumerate([r1, r2, r3, r4], 1):
    print(f"--- Test {i} ---")
    print(f"Finding: {r.finding}")
    print(f"Reasons: {r.reasons[0]}")
    print(f"Actions: {r.actions[0]}")
    print(f"Follow-up: {r.follow_ups[0]}")
    print()
