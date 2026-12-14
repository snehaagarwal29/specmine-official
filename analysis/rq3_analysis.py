"""RQ3: How do specifications change over time, and does this differ across SDD tools?

Run from the repository root:

    python analysis/rq3_analysis.py

Needs: pandas, pyarrow, scipy, matplotlib, numpy
Reads: data/spec_files.parquet, data/spec_file_commits.parquet
Writes tables and figures to results/
"""

from itertools import combinations
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import kruskal, mannwhitneyu

DATA = Path("data")
OUT = Path("results")
OUT.mkdir(exist_ok=True)

# SpecMine broad-census crawl end (dataset README).
CRAWL_END = pd.Timestamp("2026-07-11T23:59:59Z")
WINDOW = pd.Timedelta(days=30)

# Same inclusion rule as the RQ1 repository comparison:
# enough specifications, and enough repositories that one project cannot decide the test.
MIN_SPECS = 100
MIN_REPOS = 10

DISPLAY = {
    "openspec": "OpenSpec",
    "speckit": "SpecKit",
    "docs_embedded": "Docs Embedded",
    "specs_generic": "Specs Generic",
    "adhoc_other": "Ad hoc Other",
    "specweave": "SpecWeave",
    "moai": "MoAI",
    "codex": "Codex",
    "kitty_specs": "Kitty Specs",
    "conductor": "Conductor",
    "claude_code": "Claude Code",
}


def display_name(tool):
    return DISPLAY.get(tool, str(tool).replace("_", " ").title())


def effect_magnitude(delta):
    magnitude = abs(delta)
    if magnitude < 0.147:
        return "Negligible"
    if magnitude < 0.33:
        return "Small"
    if magnitude < 0.474:
        return "Medium"
    return "Large"


def holm(p_values):
    """Holm step-down adjusted p-values, returned in the original order."""
    order = sorted(range(len(p_values)), key=lambda i: p_values[i])
    adjusted = [None] * len(p_values)
    running = 0.0
    m = len(p_values)
    for rank, index in enumerate(order):
        running = max(running, min(1.0, (m - rank) * p_values[index]))
        adjusted[index] = running
    return adjusted


# ==========================================
# 1. Load commit history and specification metadata
# ==========================================

specs = pd.read_parquet(
    DATA / "spec_files.parquet",
    columns=[
        "file_url_sha16",
        "repo_id",
        "repo_name",
        "file_path",
        "spec_tool",
        "spec_role",
        "file_total_commits",
        "commit_history_status",
    ],
)

commits = pd.read_parquet(
    DATA / "spec_file_commits.parquet",
    columns=["file_url_sha16", "commit_sha", "committed_at"],
)

print("=== RQ3: SPECIFICATION EVOLUTION ===")
print("Specification rows:", len(specs))
print("Commit-history rows:", len(commits))
print(
    "History status:",
    specs["commit_history_status"].value_counts(dropna=False).to_dict(),
)

commits["committed_at"] = pd.to_datetime(commits["committed_at"], utc=True)
commits = commits.drop_duplicates(["file_url_sha16", "commit_sha"])
commits = commits.sort_values(["file_url_sha16", "committed_at"])

# Gap from the previous commit of the same file. The first commit has no gap.
commits["gap_days"] = (
    commits.groupby("file_url_sha16")["committed_at"].diff().dt.total_seconds()
    / 86400
)
# Spec files in this sample touched by the same commit.
# Large values are bulk edits: archives, renames, and scaffolding.
commits["files_in_commit"] = commits.groupby("commit_sha")[
    "file_url_sha16"
].transform("size")
commits["commit_order"] = commits.groupby("file_url_sha16").cumcount()

per_file = commits.groupby("file_url_sha16").agg(
    n_commits=("commit_sha", "size"),
    first=("committed_at", "min"),
    last=("committed_at", "max"),
    median_gap_days=("gap_days", "median"),
)
second = commits.loc[commits["commit_order"] == 1, ["file_url_sha16", "committed_at"]]
second = second.rename(columns={"committed_at": "second"}).set_index("file_url_sha16")
per_file = per_file.join(second)

df = specs.merge(
    per_file,
    on="file_url_sha16",
    how="inner",
    validate="one_to_one",
)

print("Specifications with commit history:", len(df), "of", len(specs))
print(
    "Commit-count mismatches:",
    int((df["n_commits"] != df["file_total_commits"]).sum()),
)

# An update is any commit after the commit that added the file.
df["updated"] = df["n_commits"] > 1
df["n_updates"] = df["n_commits"] - 1
df["lifespan_days"] = (df["last"] - df["first"]).dt.total_seconds() / 86400
df["age_days"] = (CRAWL_END - df["first"]).dt.total_seconds() / 86400

# Keep only files that existed for a full 30 days before the crawl ended,
# so a file created the week of the crawl is not counted as "never updated."
df["eligible_30d"] = df["first"] <= (CRAWL_END - WINDOW)
df["updated_30d"] = ((df["second"] - df["first"]) <= WINDOW).where(df["eligible_30d"])
df["archived_path"] = df["file_path"].str.contains("/archive/", regex=False)

df.to_csv(OUT / "rq3_per_spec.csv", index=False)


# ==========================================
# 2. Descriptive summaries
# ==========================================

gaps = commits.dropna(subset=["gap_days"]).merge(
    df[["file_url_sha16", "spec_tool", "spec_role"]],
    on="file_url_sha16",
    validate="many_to_one",
)


def summarise(specs_df, gap_df):
    return {
        "specs": len(specs_df),
        "repos": specs_df["repo_id"].nunique(),
        "pct_updated": 100 * specs_df["updated"].mean(),
        "pct_single_commit": 100 * (specs_df["n_commits"] == 1).mean(),
        "mean_commits": specs_df["n_commits"].mean(),
        "median_commits": specs_df["n_commits"].median(),
        "p90_commits": specs_df["n_commits"].quantile(0.9),
        "max_commits": specs_df["n_commits"].max(),
        "median_age_days": specs_df["age_days"].median(),
        "n_intervals": len(gap_df),
        "median_gap_days": gap_df["gap_days"].median(),
        "q1_gap_days": gap_df["gap_days"].quantile(0.25),
        "q3_gap_days": gap_df["gap_days"].quantile(0.75),
        "pct_gaps_under_1_day": 100 * (gap_df["gap_days"] < 1).mean(),
        "eligible_30d": int(specs_df["eligible_30d"].sum()),
        "pct_updated_30d": 100 * specs_df["updated_30d"].astype(float).mean(),
    }


size = df.groupby("spec_tool").agg(
    n=("repo_id", "size"),
    r=("repo_id", "nunique"),
)
tested_tools = size[(size["n"] >= MIN_SPECS) & (size["r"] >= MIN_REPOS)]
tested_tools = tested_tools.sort_values("n", ascending=False).index.tolist()

rows = {"ALL": summarise(df, gaps)}
for tool in df["spec_tool"].value_counts().index:
    tool_specs = df[df["spec_tool"] == tool]
    tool_gaps = gaps[gaps["spec_tool"] == tool]
    rows[tool] = summarise(tool_specs, tool_gaps)

summary = pd.DataFrame(rows).T
summary["tested"] = summary.index.map(lambda tool: tool == "ALL" or tool in tested_tools)
summary.to_csv(OUT / "rq3_tool_summary.csv")

print("\n=== TOOLS IN THE STATISTICAL COMPARISON ===")
print(summary.loc[tested_tools].round(2).to_string())

# Commit-count distribution for the stacked bar chart.
clipped = df["n_commits"].clip(upper=5)
distribution = pd.crosstab(df["spec_tool"], clipped, normalize="index")
distribution = distribution.reindex(tested_tools) * 100
distribution.columns = ["1", "2", "3", "4", "5+"]
distribution.to_csv(OUT / "rq3_commit_distribution.csv")

# Lifecycle role explains the headline rate. Archived OpenSpec changes
# are stored after the change is finished, so one commit is expected.
role_rows = {}
for role, role_specs in df.groupby("spec_role"):
    role_rows[role] = summarise(role_specs, gaps[gaps["spec_role"] == role])
role_summary = pd.DataFrame(role_rows).T.sort_values("specs", ascending=False)
role_summary.to_csv(OUT / "rq3_role_summary.csv")

print("\n=== UPDATE RATE BY SPECIFICATION ROLE ===")
print(role_summary.round(2).to_string())


# ==========================================
# 3. Repository-level statistical tests
# ==========================================

selected = df[df["spec_tool"].isin(tested_tools)].copy()
tools_per_repo = selected.groupby("repo_id")["spec_tool"].nunique()
multi_tool_repos = tools_per_repo[tools_per_repo > 1].index

print("\nRepositories in more than one compared tool:", int(len(multi_tool_repos)))
selected = selected[~selected["repo_id"].isin(multi_tool_repos)].copy()

repo = selected.groupby(["spec_tool", "repo_id"]).agg(
    specs=("updated", "size"),
    share_updated=("updated", "mean"),
    mean_commits=("n_commits", "mean"),
    share_updated_30d=("updated_30d", "mean"),
).reset_index()
repo.to_csv(OUT / "rq3_repo_level.csv", index=False)

repo_medians = repo.groupby("spec_tool")[
    ["share_updated", "mean_commits", "share_updated_30d"]
].median()
repo_medians.to_csv(OUT / "rq3_repo_medians.csv")

print("\n=== REPOSITORY MEDIANS ===")
print(repo_medians.round(3).to_string())

tests = []
pairs = []

for metric in ["share_updated", "mean_commits", "share_updated_30d"]:
    groups = {
        tool: np.asarray(
            repo.loc[repo["spec_tool"] == tool, metric].dropna(),
            dtype=np.float64,
        )
        for tool in tested_tools
    }
    samples = [groups[tool] for tool in tested_tools]
    statistic, p_value = kruskal(*samples)
    tests.append({
        "metric": metric,
        "test": "Kruskal-Wallis",
        "H": statistic,
        "p_value": p_value,
        "repos": sum(len(values) for values in groups.values()),
        "tool_categories": len(groups),
    })

    metric_pairs = []
    for tool_a, tool_b in combinations(tested_tools, 2):
        values_a = groups[tool_a]
        values_b = groups[tool_b]
        u_statistic, pair_p = mannwhitneyu(
            values_a,
            values_b,
            alternative="two-sided",
            method="asymptotic",
        )
        delta = (2 * u_statistic / (len(values_a) * len(values_b))) - 1
        metric_pairs.append({
            "metric": metric,
            "tool_a": tool_a,
            "tool_b": tool_b,
            "repos_a": len(values_a),
            "repos_b": len(values_b),
            "median_a": float(np.median(values_a)),
            "median_b": float(np.median(values_b)),
            "u_statistic": u_statistic,
            "cliffs_delta": delta,
            "effect_magnitude": effect_magnitude(delta),
            "p_value": pair_p,
        })

    adjusted = holm([row["p_value"] for row in metric_pairs])
    for row, adjusted_p in zip(metric_pairs, adjusted):
        row["p_holm"] = adjusted_p
        row["significant"] = adjusted_p < 0.05
    pairs.extend(metric_pairs)

test_df = pd.DataFrame(tests)
pair_df = pd.DataFrame(pairs)
test_df.to_csv(OUT / "rq3_statistical_tests.csv", index=False)
pair_df.to_csv(OUT / "rq3_pairwise_comparisons.csv", index=False)

print("\n=== KRUSKAL-WALLIS TESTS ===")
print(test_df.to_string(index=False))
significant = pair_df[pair_df["significant"]]
print("\n=== PAIRWISE DIFFERENCES THAT SURVIVE HOLM ===")
if len(significant):
    print(significant.round(4).to_string(index=False))
else:
    print("None")


# ==========================================
# 4. Sensitivity checks
# ==========================================

largest_repos = df["repo_id"].value_counts().head(5).index
checks = {
    "all": df,
    "without archived paths": df[~df["archived_path"]],
    "only archived paths": df[df["archived_path"]],
    "living role only": df[df["spec_role"] == "living"],
    "without 5 largest repos": df[~df["repo_id"].isin(largest_repos)],
}
sensitivity = pd.DataFrame({
    name: {
        "specs": len(subset),
        "pct_updated": 100 * subset["updated"].mean(),
        "mean_commits": subset["n_commits"].mean(),
        "median_commits": subset["n_commits"].median(),
    }
    for name, subset in checks.items()
}).T
sensitivity.to_csv(OUT / "rq3_sensitivity.csv")

later = gaps
bulk = pd.Series({
    "update_intervals": len(later),
    "pct_intervals_in_commits_touching_10plus_specs": 100
    * (later["files_in_commit"] >= 10).mean(),
    "median_gap_days_all_intervals": later["gap_days"].median(),
    "median_gap_days_without_bulk": later.loc[
        later["files_in_commit"] < 10, "gap_days"
    ].median(),
    "pct_gaps_under_1_day": 100 * (later["gap_days"] < 1).mean(),
    "distinct_commits": commits["commit_sha"].nunique(),
    "distinct_commits_touching_10plus_specs": commits.loc[
        commits["files_in_commit"] >= 10, "commit_sha"
    ].nunique(),
})
bulk.to_csv(OUT / "rq3_bulk_commits.csv", header=["value"])

print("\n=== SENSITIVITY ===")
print(sensitivity.round(2).to_string())
print(bulk.round(2).to_string())
print(
    "Share of specifications in the 5 largest repositories:",
    round(100 * df["repo_id"].isin(largest_repos).mean(), 1),
)

# One repository can dominate a tool's spec-level rate while the
# typical repository looks different. Record that concentration.
concentration = []
for tool in tested_tools:
    tool_specs = df[df["spec_tool"] == tool]
    by_repo = tool_specs.groupby(["repo_id", "repo_name"]).agg(
        specs=("updated", "size"),
        pct_updated=("updated", "mean"),
    ).reset_index()
    largest = by_repo.sort_values("specs", ascending=False).iloc[0]
    concentration.append({
        "spec_tool": tool,
        "largest_repo": largest["repo_name"],
        "largest_repo_specs": int(largest["specs"]),
        "largest_repo_share_pct": 100 * largest["specs"] / len(tool_specs),
        "largest_repo_pct_updated": 100 * largest["pct_updated"],
        "repos_with_one_spec": int((by_repo["specs"] == 1).sum()),
        "repos": len(by_repo),
    })
concentration_df = pd.DataFrame(concentration)
concentration_df.to_csv(OUT / "rq3_tool_concentration.csv", index=False)
print("\n=== LARGEST REPOSITORY WITHIN EACH COMPARED TOOL ===")
print(concentration_df.round(2).to_string(index=False))


# ==========================================
# 5. Graphs
# ==========================================

def save(name):
    plt.tight_layout()
    plt.savefig(OUT / name, dpi=200)
    plt.close()


# Graph 1. Ever-updated rate for tools with enough data.
rate = summary.loc[tested_tools].sort_values("pct_updated")
rate_labels = [
    f"{display_name(tool)} (n={int(summary.loc[tool, 'specs']):,})"
    for tool in rate.index
]

plt.figure(figsize=(9, 5))
plt.barh(rate_labels, rate["pct_updated"])
plt.xlabel("Specifications with at least one later commit (%)")
plt.title("How Often Specifications Are Updated")
plt.xlim(0, 100)
save("rq3_update_rate.png")

# Graph 2. Commits per specification.
order = rate.index.tolist()
plot_distribution = distribution.loc[order]
plot_distribution.index = [display_name(tool) for tool in order]

plt.figure(figsize=(9, 5))
plot_distribution.plot(kind="barh", stacked=True, ax=plt.gca(), width=0.75)
plt.xlabel("Specifications (%)")
plt.ylabel("")
plt.title("Commits per Specification")
plt.legend(title="Commits", bbox_to_anchor=(1.02, 1), loc="upper left")
save("rq3_commits_per_spec.png")

# Graph 3. Time between updates. Outliers are hidden; the axis is log-scaled
# because many gaps are under a day and a few span months.
interval_order = rate.index.tolist()
plt.figure(figsize=(9, 5))
plt.boxplot(
    [
        gaps.loc[gaps["spec_tool"] == tool, "gap_days"].clip(lower=1 / 1440)
        for tool in interval_order
    ],
    tick_labels=[display_name(tool) for tool in interval_order],
    orientation="horizontal",
    showfliers=False,
)
plt.xscale("log")
plt.xlabel("Days between consecutive commits (log scale)")
plt.title("Time Between Specification Updates")
save("rq3_update_intervals.png")

# Graph 4. The same rate split by the dataset's specification role.
role_order = role_summary.sort_values("pct_updated")
role_names = {
    "na": "No assigned role",
    "change_proposal": "Change proposal",
    "archived": "Archived",
    "living": "Living",
    "feature": "Feature",
    "config": "Config",
}
role_labels = [
    f"{role_names.get(role, role)} (n={int(role_summary.loc[role, 'specs']):,})"
    for role in role_order.index
]

plt.figure(figsize=(9, 5))
plt.barh(role_labels, role_order["pct_updated"])
plt.xlabel("Specifications with at least one later commit (%)")
plt.title("Update Rate by Specification Role")
plt.xlim(0, 100)
save("rq3_update_by_role.png")

print("\nRQ3 analysis complete.")
print("Results saved to results/")
