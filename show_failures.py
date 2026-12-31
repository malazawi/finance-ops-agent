import pandas as pd

df = pd.read_csv("rag_eval_results.csv")
failures = df[df["passed"] == False]

for _, row in failures.iterrows():
    print("=" * 60)
    print(f"Q: {row['question']}")
    print(f"Expected: {row['expected']}")
    print(f"Retrieved: {row['retrieved']}  (search found it: {row['retrieval_ok']})")
    print(f"Cited: {row['cited']}")
    print(f"Answer: {row['answer']}")