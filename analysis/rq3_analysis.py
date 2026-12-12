"""RQ3: How do specifications evolve over time, and does it differ across SDD tools?

Run from the repository root:  python analysis/rq3_analysis.py
Needs: pandas, pyarrow, scipy, matplotlib
"""
from itertools import combinations
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu

DATA, OUT = Path("data"), Path("results")
OUT.mkdir(exist_ok=True)
CRAWL_END = pd.Timestamp("2026-07-11T23:59:59Z")  # census crawl end (dataset README)
WINDOW = pd.Timedelta(days=30)

specs = pd.read_parquet(DATA / "spec_files.parquet", columns=[
    "file_url_sha16", "repo_id", "file_path", "spec_tool",
    "file_total_commits", "commit_history_status"])
commits = pd.read_parquet(DATA / "spec_file_commits.parquet", columns=[
    "file_url_sha16", "commit_sha", "committed_at"])

# --- Clean and validate ---------------------------------------------------
commits["committed_at"] = pd.to_datetime(commits["committed_at"], utc=True)
commits = (commits.drop_duplicates(["file_url_sha16", "commit_sha"])
           .sort_values(["file_url_sha16", "committed_at"]))
commits["gap_days"] = (commits.groupby("file_url_sha16")["committed_at"]
                       .diff().dt.total_seconds() / 86400)
# How many spec files each commit touched (bulk commits = scaffolding, moves, etc.)
commits["files_in_commit"] = commits.groupby("commit_sha")["file_url_sha16"].transform("size")

per = commits.groupby("file_url_sha16").agg(
    n_commits=("commit_sha", "size"),
    first=("committed_at", "min"),
    last=("committed_at", "max"),
    second=("committed_at", lambda x: x.iloc[1] if len(x) > 1 else pd.NaT),
    median_gap_days=("gap_days", "median"),
).reset_index()
df = specs.merge(per, on="file_url_sha16", how="inner", validate="one_to_one")

print("Specs:", len(df), "of", len(specs))
print("History status:", specs["commit_history_status"].value_counts(dropna=False).to_dict())
print("Commit count mismatches:", int((df.n_commits != df.file_total_commits).sum()))

df["updated"] = df.n_commits > 1
df["n_updates"] = df.n_commits - 1
df["lifespan_days"] = (df["last"] - df["first"]).dt.total_seconds() / 86400
# Fixed 30-day follow-up, so older and newer specs are compared fairly
df["eligible_30d"] = df["first"] <= CRAWL_END - WINDOW
df["updated_30d"] = ((df.second - df["first"]) <= WINDOW).where(df.eligible_30d)
df["archived_path"] = df.file_path.str.contains("/archive/", regex=False)
df.to_csv(OUT / "rq3_per_spec.csv", index=False)

# Same inclusion rule as RQ1: >=100 specs and >=10 repositories
size = df.groupby("spec_tool").agg(n=("repo_id", "size"), r=("repo_id", "nunique"))
tools = size[(size.n >= 100) & (size.r >= 10)].sort_values("n", ascending=False).index.tolist()
gaps = commits.dropna(subset=["gap_days"]).merge(
    df[["file_url_sha16", "spec_tool"]], on="file_url_sha16")

def summarise(d, g):
    return {
        "specs": len(d), "repos": d.repo_id.nunique(),
        "pct_updated": 100 * d.updated.mean(),
        "mean_commits": d.n_commits.mean(), "median_commits": d.n_commits.median(),
        "p90_commits": d.n_commits.quantile(.9), "max_commits": d.n_commits.max(),
        "n_intervals": len(g),
        "median_gap_days": g.gap_days.median(),
        "q1_gap_days": g.gap_days.quantile(.25), "q3_gap_days": g.gap_days.quantile(.75),
        "eligible_30d": int(d.eligible_30d.sum()),
        "pct_updated_30d": 100 * d.updated_30d.astype(float).mean(),
    }

rows = {"ALL": summarise(df, gaps)}
for t in tools:
    rows[t] = summarise(df[df.spec_tool == t], gaps[gaps.spec_tool == t])
summary = pd.DataFrame(rows).T
summary.to_csv(OUT / "rq3_tool_summary.csv")
print("\n", summary.round(2).T.to_string())

# --- Repository-level tests (specs in one repo are not independent) -------
sel = df[df.spec_tool.isin(tools)]
n_tools = sel.groupby("repo_id").spec_tool.nunique()
print("\nRepos excluded (in >1 compared category):", int((n_tools > 1).sum()))
sel = sel[sel.repo_id.isin(n_tools[n_tools == 1].index)]
repo = sel.groupby(["spec_tool", "repo_id"]).agg(
    specs=("updated", "size"), share_updated=("updated", "mean"),
    mean_commits=("n_commits", "mean"),
    share_updated_30d=("updated_30d", lambda x: x.astype(float).mean()),
).reset_index()
repo.to_csv(OUT / "rq3_repo_level.csv", index=False)

tests, pairs = [], []
for metric in ["share_updated", "mean_commits", "share_updated_30d"]:
    groups = {t: repo.loc[repo.spec_tool == t, metric].dropna() for t in tools}
    h, p = kruskal(*groups.values())
    tests.append({"metric": metric, "H": h, "p": p,
                  "repos": sum(map(len, groups.values()))})
    res = []
    for a, b in combinations(tools, 2):
        u, pv = mannwhitneyu(groups[a], groups[b])
        res.append({"metric": metric, "tool_a": a, "tool_b": b,
                    "median_a": groups[a].median(), "median_b": groups[b].median(),
                    "cliffs_delta": 2 * u / (len(groups[a]) * len(groups[b])) - 1,
                    "p": pv})
    # Holm correction within each metric
    res.sort(key=lambda r: r["p"])
    running = 0
    for i, r in enumerate(res):
        running = max(running, min(1, (len(res) - i) * r["p"]))
        r["p_holm"] = running
    pairs += res
pd.DataFrame(tests).to_csv(OUT / "rq3_statistical_tests.csv", index=False)
pd.DataFrame(pairs).to_csv(OUT / "rq3_pairwise_comparisons.csv", index=False)
print(pd.DataFrame(tests).to_string(index=False))
sig = pd.DataFrame(pairs).query("p_holm < .05")
print(sig.to_string(index=False) if len(sig) else "No pairwise differences survive Holm.")
print(repo.groupby("spec_tool")[["share_updated", "mean_commits", "share_updated_30d"]].median())

# --- Sensitivity checks ---------------------------------------------------
top_repo = df.repo_id.value_counts()
checks = {
    "all": df,
    "without archived paths": df[~df.archived_path],
    "only archived paths": df[df.archived_path],
    "without 5 largest repos": df[~df.repo_id.isin(top_repo.head(5).index)],
}
sens = pd.DataFrame({k: {"specs": len(d), "pct_updated": 100 * d.updated.mean(),
                         "mean_commits": d.n_commits.mean()} for k, d in checks.items()}).T
later = commits[commits.gap_days.notna()]
bulk = {"pct_update_events_in_commits_touching_10plus_specs": 100 * (later.files_in_commit >= 10).mean(),
        "median_gap_days_without_bulk": later[later.files_in_commit < 10].gap_days.median(),
        "pct_gaps_under_1_day": 100 * (later.gap_days < 1).mean()}
sens.to_csv(OUT / "rq3_sensitivity.csv")
pd.Series(bulk).to_csv(OUT / "rq3_bulk_commits.csv", header=["value"])
print(sens.round(2), "\n", pd.Series(bulk).round(2))
print("Top 5 repo share of specs:", round(100 * top_repo.head(5).sum() / len(df), 1))

# --- Graphs ---------------------------------------------------------------
def save(name):
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=200)
    plt.close()

t = summary.loc[tools]
x = np.arange(len(tools))
plt.figure(figsize=(8, 4.5))
plt.bar(x - .2, t.pct_updated, .4, label="Ever updated")
plt.bar(x + .2, t.pct_updated_30d, .4, label="Updated within 30 days")
plt.xticks(x, tools)
plt.ylabel("% of specifications")
plt.title("RQ3: Specifications updated after first commit")
plt.legend()
save("rq3_update_rate.png")

plt.figure(figsize=(8, 4.5))
bins = df.n_commits.clip(upper=5)
dist = pd.crosstab(df.spec_tool, bins, normalize="index").loc[tools] * 100
dist.columns = ["1", "2", "3", "4", "5+"]
dist.plot(kind="bar", stacked=True, ax=plt.gca(), rot=0)
plt.ylabel("% of specifications")
plt.xlabel("")
plt.title("RQ3: Commits per specification")
plt.legend(title="Commits", bbox_to_anchor=(1.01, 1))
save("rq3_commits_per_spec.png")

plt.figure(figsize=(8, 4.5))
plt.boxplot([gaps.loc[gaps.spec_tool == n, "gap_days"].clip(lower=1 / 1440) for n in tools],
            tick_labels=tools, showfliers=False)
plt.yscale("log")
plt.ylabel("Days between commits (log scale)")
plt.title("RQ3: Time between specification updates")
save("rq3_update_intervals.png")
