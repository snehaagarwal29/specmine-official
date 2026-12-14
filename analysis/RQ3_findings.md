# RQ3: Specification Evolution

## Research Question

How do specifications change over time, and do update patterns differ across specification-driven development (SDD) tools?

## 1. Methodology

We examined the SpecMine 500-repository sample to measure how specification files are revised after they are first committed.

The analysis used two tables:

- `spec_files.parquet`: one row per specification, including the SDD tool, repository, file path, specification role, and the dataset's recorded commit count.
- `spec_file_commits.parquet`: one row per commit that touched a specification file, including the commit hash and committer timestamp.

The sample contains 28,583 specifications from 415 repositories and 42,376 specification-commit rows. Every specification has `commit_history_status = done`. Recomputing the commit count from `spec_file_commits.parquet` matched `file_total_commits` for every file, so no specification was dropped for missing history. The history contains 11,804 distinct commits.

The crawl ends on 2026-07-11. A file created near that date has had little time to be revised, which matters for the comparisons below.

We used the following measures. The unit of analysis is the specification file.

1. **Ever updated.** A specification is updated if it has at least one commit after the commit that added it. Equivalently, its commit count is greater than 1.
2. **Commits per specification.** The number of distinct commits that touch the file, summarized by the mean, median, 90th percentile, and maximum, and by the share of files with 1, 2, 3, 4, or 5 or more commits.
3. **Time between updates.** For each pair of consecutive commits to the same file, the gap in days. Files with one commit contribute no gap. We report the median and the interquartile range, and the percentage of gaps shorter than one day.
4. **Update within 30 days.** Among specifications whose first commit was at least 30 days before the crawl ended, whether the second commit fell inside that 30-day window. Files created in the last 30 days are excluded rather than counted as never updated.
5. **Tool comparison.** The same measures, computed separately for each SDD tool.
6. **Specification role.** The dataset labels files as `living`, `change_proposal`, `archived`, `feature`, `config`, or `na`. Archived and living labels are almost entirely an OpenSpec distinction. Feature labels are almost entirely SpecKit.

Statistical comparison used the same inclusion rule as the RQ1 repository analysis: a tool needs at least 100 specifications and at least 10 repositories. Five tools meet that rule: OpenSpec, SpecKit, Docs Embedded, Specs Generic, and Ad hoc Other. The other tools are reported descriptively and are not tested, because a percentage from two or three repositories can be decided by a single project.

Specifications in the same repository are not independent. Tests are therefore run on repository summaries, not on individual files. Repositories that contain more than one of the five compared tools are excluded, so the same repository is not treated as two independent observations. For each remaining repository we compute the share of its specifications that were ever updated, the mean commits per specification, and the 30-day update share. We compare tools with a Kruskal-Wallis test and, when that test is significant, with pairwise Mann-Whitney U tests. Pairwise p-values are adjusted with the Holm procedure within each metric. Effect size is Cliff's delta, with the same magnitude cutoffs used in RQ1: below 0.147 is negligible, below 0.33 is small, below 0.474 is medium, and at or above 0.474 is large.

We also checked whether the headline rate depends on archived paths, on living specifications only, or on the five largest repositories, and whether many updates are bulk commits that touch 10 or more specification files in this sample.

## 2. Overall Update Frequency

Most specification files are committed once and not revised.

| Measure | Result |
|---|---:|
| Specifications | 28,583 |
| Repositories | 415 |
| Specifications with exactly one commit | 23,532 |
| Specifications updated at least once | 5,051 |
| Share never updated | 82.33% |
| Share ever updated | 17.67% |
| Mean commits per specification | 1.48 |
| Median commits per specification | 1 |
| 90th percentile of commits | 2 |
| Maximum commits | 106 |

The median file is never updated. Even the 90th percentile has only two commits, so a long revision history is uncommon. The mean of 1.48 is pulled up by a small number of frequently edited files.

This should not be read as "82% of requirements were written and forgotten." Section 6 shows that about half of the files are archived OpenSpec changes, which the workflow stores after the change is finished. Those files are expected to have one commit.

## 3. Commits per Specification

The distribution is concentrated at one commit for every tool with enough data to compare.

| SDD tool | Specs | Repos | 1 commit | 2 | 3 | 4 | 5+ | Ever updated |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| OpenSpec | 22,132 | 147 | 84.09% | 8.90% | 2.55% | 1.38% | 3.08% | 15.91% |
| SpecKit | 1,863 | 85 | 76.38% | 13.63% | 4.83% | 1.61% | 3.54% | 23.62% |
| Docs Embedded | 1,500 | 49 | 89.67% | 7.73% | 1.00% | 0.20% | 1.40% | 10.33% |
| Specs Generic | 484 | 36 | 78.51% | 7.85% | 1.65% | 0.62% | 11.36% | 21.49% |
| Ad hoc Other | 253 | 90 | 68.77% | 15.02% | 7.51% | 1.98% | 6.72% | 31.23% |

OpenSpec accounts for 22,132 of 28,583 specifications (77.43%), so the overall 17.67% rate is largely an OpenSpec rate. Among the five compared tools, the ever-updated rate ranges from 10.33% (Docs Embedded) to 31.23% (Ad hoc Other). Ad hoc Other is the smallest of these groups.

Tools with fewer than 10 repositories are not in the table above. Two are large enough to mention and small enough to misread: SpecWeave has 962 specifications in 3 repositories and a 16.22% update rate. MoAI has 648 specifications in 3 repositories and a 77.78% update rate. MoAI's rate is real for those three repositories. It is not a stable estimate for the tool.

## 4. Time Between Specification Updates

When a specification is updated, the next commit usually comes quickly. The 23,532 single-commit files do not contribute a gap.

| Measure | Result |
|---|---:|
| Intervals between consecutive commits | 13,793 |
| Median gap | 1.90 days |
| First quartile | 0.17 days (about 4 hours) |
| Third quartile | 13.28 days |
| Gaps shorter than one day | 42.35% |
| Intervals that sit in a commit touching 10 or more specs | 43.94% |
| Distinct commits | 11,804 |
| Distinct commits touching 10 or more specs | 689 |
| Median gap after removing those bulk commits | 0.75 days |

A median of 1.90 days, with 42.35% of gaps under one day, means revisions cluster during a short burst of work. It does not look like specifications being maintained for months.

The median gap differs by tool:

| SDD tool | Intervals | Median gap (days) | Q1 | Q3 | Gaps under 1 day |
|---|---:|---:|---:|---:|---:|
| OpenSpec | 9,587 | 3.59 | 0.46 | 17.66 | 34.98% |
| SpecKit | 968 | 0.75 | 0.02 | 7.43 | 54.44% |
| Docs Embedded | 689 | 0.12 | 0.01 | 2.05 | 68.94% |
| Specs Generic | 293 | 0.87 | 0.01 | 6.36 | 63.48% |
| Ad hoc Other | 255 | 1.35 | 0.06 | 9.78 | 45.49% |

OpenSpec's median gap is the longest of the five, at 3.59 days. Docs Embedded's median gap is about three hours, and 68.94% of its gaps are under a day. Those Docs Embedded files are also very new: their median age at the crawl was 9.68 days, against 75.72 days for the sample as a whole. A short gap is easier to observe when the file has only existed for about a week.

Many of the short gaps are not a single requirement being edited. Of the 13,793 intervals, 43.94% belong to a commit that also touches at least 10 specification files. Examples of those commit messages include archiving completed OpenSpec changes and syncing a set of spec files in one commit. Removing those bulk commits shortens the median gap from 1.90 days to 0.75 days, so the remaining edits are even more tightly clustered. Bulk commits are common enough that "an update" often means a repository-wide spec change rather than maintenance of one specification.

## 5. Were New Specifications Updated Within 30 Days?

Comparing "ever updated" treats a file created the day before the crawl the same as a file that has existed for months. Restricting to files with at least 30 days of observable history avoids that.

| SDD tool | Specs old enough | Updated within 30 days | Median age (days) |
|---|---:|---:|---:|
| All specifications | 23,463 | 14.83% | 75.72 |
| OpenSpec | 18,914 | 12.26% | 77.33 |
| SpecKit | 1,684 | 22.86% | 99.63 |
| Docs Embedded | 165 | 26.06% | 9.68 |
| Specs Generic | 365 | 23.29% | 64.78 |
| Ad hoc Other | 212 | 29.25% | 79.62 |

The 30-day rate is lower than the ever-updated rate for the sample as a whole (14.83% versus 17.67%), which is expected: some updates happen after the first month. The ordering of the tools is similar, except Docs Embedded. Only 165 of its 1,500 specifications are old enough to include, because the median Docs Embedded file was about 10 days old when the data were collected. Its 26.06% figure is a percentage of 165 files, not of 1,500, and should not be compared with the other tools' 30-day rates.

## 6. Specification Role Explains the Headline Rate

The dataset's `spec_role` field separates files that are meant to keep changing from files that have been stored after a change finished.

| Role | Specs | Repos | Ever updated | Mean commits | Median gap (days) | Updated within 30 days |
|---|---:|---:|---:|---:|---:|---:|
| Archived | 14,708 | 126 | 3.37% | 1.04 | 12.66 | 2.09% of 12,875 |
| Living | 4,985 | 130 | 48.99% | 2.62 | 3.18 | 42.18% of 4,277 |
| No assigned role | 4,524 | 198 | 27.39% | 1.73 | 0.56 | 27.30% of 2,802 |
| Change proposal | 2,196 | 93 | 19.03% | 1.32 | 0.83 | 15.84% of 1,534 |
| Feature | 1,781 | 81 | 22.91% | 1.52 | 0.60 | 22.04% of 1,606 |
| Config | 389 | 35 | 12.60% | 1.44 | 1.28 | 12.20% of 369 |

Archived files are 14,708 of 28,583 specifications (51.46%). Almost all of them are OpenSpec, and 3.37% were updated. Living files, also almost all OpenSpec, were updated 48.99% of the time, with a mean of 2.62 commits. Active change proposals sit in between, at 19.03%. SpecKit feature files were updated 22.91% of the time.

Removing paths that contain `/archive/` raises the ever-updated rate from 17.67% to 33.02% (13,744 files). The archived paths alone are updated 3.46% of the time (14,839 files). The path check and the `archived` role agree closely: every archived-role file has `/archive/` in its path.

The overall result and the role result answer different questions. Across every collected file, revision is uncommon, because the sample contains a large archive of finished changes. Among living specifications, about half are revised, usually over a few days rather than over the life of the repository. The median living file still has one commit. "Living" in the dataset is a role label, not a guarantee that the file was edited again.

## 7. Statistical Comparison Across Tools

Repository-level Kruskal-Wallis tests, after dropping 35 repositories that appear in more than one compared tool (334 repositories remain):

| Metric | H | p-value | Repositories |
|---|---:|---:|---:|
| Share ever updated | 14.95 | 0.0048 | 334 |
| Mean commits per specification | 15.12 | 0.0045 | 334 |
| Share updated within 30 days | 7.48 | 0.113 | 303 |

The ever-updated share and the mean commit count differ across tools. The 30-day update share does not.

Four pairwise comparisons remain significant after Holm correction:

| Metric | Comparison | Repository medians | Cliff's delta | Magnitude | Holm p |
|---|---|---|---:|---|---:|
| Share ever updated | OpenSpec vs Docs Embedded | 0.13 vs 1.00 | -0.34 | Medium | 0.015 |
| Mean commits | OpenSpec vs Docs Embedded | 1.24 vs 2.00 | -0.31 | Small | 0.035 |
| Mean commits | Docs Embedded vs Specs Generic | 2.00 vs 1.00 | 0.44 | Medium | 0.039 |
| Mean commits | Docs Embedded vs Ad hoc Other | 2.00 vs 1.00 | 0.30 | Small | 0.047 |

These repository medians do not match the specification-level rates, and the reason is the unit of analysis.

At the specification level, Docs Embedded is the least often updated tool (10.33%). At the repository level, its median repository has a 100% update share and a mean of 2 commits. That happens because each repository counts once. Docs Embedded has 49 repositories, and 35 of them contain a single specification. One repository, `metorial/metorial`, contains 1,165 of the 1,500 Docs Embedded specifications (77.67%), and only 6.35% of those files were updated. The typical small repository can show an update while the typical specification does not.

OpenSpec's largest repository, `langoai/lango`, contains 12.24% of OpenSpec files. SpecKit's largest contains 10.47%. Ad hoc Other's largest contains 13.83%. None of those concentrations is comparable to Docs Embedded. The significant Docs Embedded comparisons should be reported as a difference in the typical repository, not as evidence that Docs Embedded specifications are revised more often than OpenSpec specifications. The specification-level chart shows the opposite.

The five largest repositories in the whole sample hold 33.6% of specifications. Removing them changes the ever-updated rate from 17.67% to 20.63%. The headline rate is not an artifact of those five repositories alone.

## 8. Discussion

Specification files in this sample are mostly written once. 82.33% have a single commit, the median commit count is 1, and half of all files are archived OpenSpec changes that are updated only 3.37% of the time.

The files that are supposed to remain current look different. Living specifications are updated 48.99% of the time. When any file is updated, the next commit usually arrives in a few days, and often on the same day. A large share of those updates are bulk commits that archive or sync many specification files together.

Tool differences are real at the repository level for the ever-updated share and the mean commit count, and they are not significant for the 30-day rate. They are smaller, and easier to misread, than the difference between an archived change and a living specification. Docs Embedded's low specification-level rate is tied to one very large, very new repository. Its high repository-level median is tied to many repositories that contain one file.

Together with RQ1 and RQ2, the results describe specifications that are often short-lived project artifacts: created with a change, sometimes edited while that change is in progress, and then archived, rather than maintained as long-lived documents.

## 9. Limitations

1. **The sample is not the population.** SpecMine's README states that the 500-repository sample is star-curated and is not representative of the full corpus. These rates should not be generalized to all GitHub specifications.
2. **OpenSpec dominates the sample.** OpenSpec is 77.43% of specifications. An overall percentage is mostly an OpenSpec percentage.
3. **Archived files are frozen by design.** A single commit on an archived change is the expected outcome of the OpenSpec workflow. It is not evidence that the requirement was ignored.
4. **A commit is not a semantic edit.** This analysis counts commits that touch the file. It does not diff the Markdown. A commit can rename a file, move it into an archive, or change formatting without changing the requirements.
5. **Bulk commits.** 43.94% of update intervals come from commits that touch at least 10 specification files. Those events inflate update counts if each file is treated as an independent maintenance decision.
6. **Right-censoring.** Files created shortly before 2026-07-11 had little time to change. Docs Embedded's median age is 9.68 days, and only 165 of 1,500 of its files enter the 30-day comparison.
7. **Repository weight.** Specification-level rates give large repositories more influence. Repository-level tests give every repository equal weight, including repositories with one specification. Both are reported because they answer different questions. Neither is a weighted estimate for a typical developer.
8. **Small tools.** SpecWeave, MoAI, Codex, and several other tools have fewer than 10 repositories. Their percentages are descriptive only.
9. **No content-level or code-level link in this question.** The analysis does not measure whether an update changed a requirement, or whether the same commit changed implementation code. RQ2 measures specification-and-code co-change in pull requests, which is a related but different question.

## 10. Conclusion

Most specification files in the SpecMine sample are not revised after they are added: 82.33% have one commit, and the median file has one commit. That result is driven by archived OpenSpec changes, 3.37% of which are updated. Living specifications are updated 48.99% of the time.

Updates that do occur are fast and often batched. The median gap is 1.90 days, 42.35% of gaps are under one day, and 43.94% of gaps come from commits that touch 10 or more specification files.

Across tools with at least 100 specifications and 10 repositories, specification-level update rates range from 10.33% to 31.23%. Repository-level tests find differences in the ever-updated share and the mean commit count, but not in the 30-day update rate. The pairwise differences that survive correction are sensitive to Docs Embedded's mixture of many one-file repositories and one repository that holds 77.67% of that tool's files.

The practical conclusion is that specification evolution in this sample follows the lifecycle of a change, not the lifecycle of a standing document. Role and age explain more of the update pattern than the choice of SDD tool.
