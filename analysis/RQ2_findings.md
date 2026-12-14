# RQ2: Specification-to-Code Traceability

## Research Question

To what extent do software specifications maintain explicit traceability to implementation code, and how does this vary across specification-driven development (SDD) tools?

## 1. Methodology

We examined the SpecMine dataset to measure the relationship between specification artifacts and implementation code.

The analysis used the following datasets:

- `spec_files.parquet`: specification metadata, including tool, repository, file path, and specification role.
- `spec_links.parquet`: relationships between specifications and other artifacts.
- `openspec_code_refs.parquet`: OpenSpec task-to-code references, including task completion and code-file existence information.
- `pull_requests.parquet` and `pr_files.parquet`: pull-request metadata and individual changed files.

We used the following measures:

1. **Explicit code-link rate:** The percentage of unique specifications with at least one relationship recorded as `rel = code` in `spec_links.parquet`.
2. **Tool-level traceability:** The percentage of specifications with an explicit code link, calculated separately for each SDD tool.
3. **Reference provenance:** The dataset's recorded source for code references, including task-derived (`tasks`), content-derived (`content`), and tree-derived (`tree`) references.
4. **Code-file existence:** For OpenSpec references, whether the referenced code path existed in the repository tree at the recorded anchor commit.
5. **PR co-change:** The percentage of specification-touching pull requests that also modified code files.
6. **Manual validation:** Inspection of selected specification-to-code references and pull requests to examine whether recorded references corresponded to actual code changes.

All specification-level rates use unique specification IDs as the unit of analysis. The provenance comparison counts distinct specifications within each provenance category; a specification can appear in more than one category.

## 2. Overall Explicit Code-Link Results

The dataset contains 28,583 unique specifications. Of these, 9,796 have at least one recorded explicit code reference.

| Measure | Result |
|---|---:|
| Total specifications | 28,583 |
| Specifications with code links | 9,796 |
| Specifications without code links | 18,787 |
| Overall explicit code-link rate | 34.27% |
| Total recorded code-link rows | 105,859 |

The results indicate that approximately one-third of the collected specifications have at least one explicit code reference recorded in the dataset.

This should not be interpreted as evidence that the remaining specifications were never implemented. A specification may be implemented without a recorded direct code link, and the dataset's extraction methods may not capture every relationship between specification and implementation.

The broader link dataset also contains relationships such as sibling artifacts, pull requests, issues, and branches. These are distinct from direct code references.

## 3. Traceability Across SDD Tools

The explicit code-link rate varies substantially across tools.

| SDD tool | Total specs | Linked specs | Link rate |
|---|---:|---:|---:|
| OpenSpec | 22,132 | 9,637 | 43.54% |
| SpecKit | 1,863 | 13 | 0.70% |
| Docs Embedded | 1,500 | 26 | 1.73% |
| SpecWeave | 962 | 9 | 0.94% |
| MoAI | 648 | 14 | 2.16% |
| Specs Generic | 484 | 9 | 1.86% |
| Codex | 266 | 0 | 0.00% |
| Kitty Specs | 260 | 1 | 0.38% |
| Ad hoc Other | 253 | 79 | 31.23% |
| Conductor | 116 | 0 | 0.00% |

OpenSpec has the highest link rate among the larger tool categories, with 43.54% of its specifications containing at least one explicit code reference. Ad hoc Other also has a relatively high rate, although its sample is much smaller.

SpecKit, Docs Embedded, SpecWeave, and MoAI have substantially lower recorded rates.

These differences should be interpreted cautiously. OpenSpec accounts for approximately 77% of the specifications in the dataset, and the tools differ in their artifact structures and in how code references are extracted. Tools with very small samples should not be meaningfully ranked against tools with hundreds or thousands of specifications.

## 4. Reference Provenance and Tool Differences

We investigated the provenance of code references to understand why recorded link rates differ across tools.

The results show distinct patterns:

- **OpenSpec:** 9,634 specifications have task-derived code references. Five have content-derived references. These categories overlap, so their counts should not be added to obtain the total number of linked specifications.
- **SpecKit:** All 13 linked specifications have content-derived references.
- **Docs Embedded:** All 26 linked specifications have content-derived references.
- **SpecWeave:** All 9 linked specifications have content-derived references.
- **MoAI:** All 14 linked specifications have content-derived references.
- **Ad hoc Other:** 79 specifications have tree-derived references, while one has a content-derived reference.
- **Specs Generic:** References include both content-derived and tree-derived provenance.

At the individual reference-row level, 105,256 of the 105,859 code-link rows have `tasks` provenance, 440 have `tree` provenance, and 163 have `content` provenance.

This provides an important explanation for the differences in tool-level link rates. OpenSpec references are overwhelmingly derived from task lists, while several other tools' references are primarily detected from specification content.

Therefore, the higher OpenSpec rate may partly reflect the dataset's ability to extract task-to-code references from OpenSpec artifacts. The comparison does not establish that OpenSpec users necessarily maintain better implementation traceability than users of other tools.

## 5. OpenSpec Code-File Existence

We further examined `openspec_code_refs.parquet`, which records task-to-code references resolved against a repository tree at an anchor commit.

| Measure | Result |
|---|---:|
| Total OpenSpec code references | 30,435 |
| References with known existence status | 29,292 |
| References to existing files | 26,513 |
| References to files not found at anchor | 2,779 |
| References with unknown existence status | 1,143 |
| Existence rate among known references | 90.51% |

Among references with a known existence status, 90.51% pointed to files present in the repository tree at the anchor commit.

The dataset also records whether the task naming the code path was checked off:

| Task status | File absent | File present | Total with known status |
|---|---:|---:|---:|
| Not checked off (`task_done = 0`) | 828 | 3,716 | 4,544 |
| Checked off (`task_done = 1`) | 1,951 | 22,797 | 24,748 |
| Total | 2,779 | 26,513 | 29,292 |

Among references with known existence status, 86.5% were associated with checked-off tasks. The file-existence rate was 92.1% for checked-off tasks and 81.8% for tasks not checked off.

This is an association, not evidence that checking off a task causes a file to exist. File existence at the anchor commit also does not establish that the file correctly implements the requirement. A path may exist without containing the relevant functionality.

This existence analysis applies specifically to the OpenSpec reference dataset and should not be generalized to all SDD tools.

## 6. Pull-Request Co-Change Analysis

We examined whether pull requests that modify specification artifacts also modify implementation code.

| Measure | Result |
|---|---:|
| Specification-touching PRs | 5,318 |
| PRs also modifying code | 4,277 |
| PR co-change rate | 80.42% |

The results show that most specification-touching pull requests also modify code files.

The co-change rate varies by tool:

| Tool | PRs | Co-change rate |
|---|---:|---:|
| OpenSpec | 3,520 | 82.98% |
| SpecKit | 1,481 | 79.34% |
| MoAI | 187 | 43.85% |
| Claude Code | 67 | 74.63% |
| Conductor | 49 | 73.47% |
| Codex | 15 | 100.00% |

Some remaining tool categories have very small PR samples, so their rates should be interpreted cautiously.

PR co-change provides evidence that specification and implementation artifacts are often updated together. However, it does not prove that a particular code change correctly implements a particular requirement. It is also a different measure from explicit specification-to-code linking: a PR can modify both types of files without recording a direct link between them.

## 7. Manual Inspection of Specification-to-Code References and PRs

We manually examined selected examples to understand how recorded code references relate to actual repository changes.

### Example 1: UseJunior/safe-docx, PR #228

**PR title:** `fix(docx-core): fragment w:fldChar outside w:del per ECMA-376 Part 4`

This pull request modified both OpenSpec artifacts and implementation code.

The corresponding OpenSpec task-to-code reference dataset contained four references for the change:

- `packages/docx-core/src/integration/field-fragmentation.test.ts`
- `packages/docx-core/src/baselines/atomizer/inPlaceModifier.ts`
- `packages/docx-core/src/pipeline.ts`
- `packages/docx-core/src/integration/lean-spec-bridge.test.ts`

All four references were marked as checked off and present at the anchor commit. All four also matched code files changed in PR #228.

This example demonstrates a case in which task-derived code references correspond closely to the implementation files modified in the pull request.

A limitation is that the original task descriptions were not available in the collected specification content, so this check validates path correspondence rather than the semantic correctness of each implementation.

### Example 2: elastic/esdiag, PR #267

**PR title:** `feat: unify shared /events stream and remove async-stream`

This pull request modified both specification artifacts and implementation code. It included eight specification-related files and ten code-classified files.

However, no extracted OpenSpec task-to-code references were found for the specific `2026-03-03-event-stream` change.

The corresponding specification documents were present in the dataset, and their content had been collected successfully. The repository also contained 70 task-to-code references associated with other changes.

This example demonstrates that a pull request can modify specifications and implementation code together without producing extracted task-to-code references for that particular change.

The absence of extracted references does not prove that the original task list contained no code paths. The task text and the original extraction implementation were not available for inspection.

### Manual Inspection Summary

The two examples illustrate different relationships:

- In safe-docx, all four extracted references matched code files modified in the PR.
- In esdiag, specification and code files changed together, but no task-to-code references were extracted for that change.

These examples are illustrative rather than statistically representative. They support the distinction between explicit task-to-code references and broader specification/code co-change, but they are not sufficient to estimate how frequently either pattern occurs across all repositories.

## 8. Discussion

The findings suggest that specification-to-code traceability has multiple dimensions.

First, explicit code references are not present in every collected specification. Only 34.27% of specifications have a recorded direct code link.

Second, the recorded link rate differs substantially across SDD tools. OpenSpec's higher rate is closely associated with task-derived code-reference extraction. Other tools primarily show content-derived references or have few recorded links.

Third, the OpenSpec code-existence analysis indicates that most references with known status point to files present at the anchor commit. However, file existence alone is not a measure of implementation correctness.

Finally, PR co-change is considerably more common than explicit code linking. The 80.42% co-change rate indicates that specification and code artifacts are frequently modified together, even though a direct traceability relationship may not be recorded.

Together, these findings suggest that explicit links, repository-level file existence, and PR co-change capture related but distinct aspects of specification-to-implementation traceability.

## 9. Limitations

Several limitations should be considered when interpreting these results:

1. **Extraction differences:** Code references are identified through different provenance mechanisms across tools. This limits direct comparisons of link rates.
2. **Missing explicit links:** A lack of a recorded code reference does not mean that a specification was not implemented.
3. **File existence versus correctness:** A file existing at an anchor commit does not establish that it implements the requirement correctly.
4. **PR co-change versus direct traceability:** A PR modifying both specification and code files does not necessarily establish a direct relationship between a specific requirement and a specific implementation.
5. **Tool sample sizes:** Some tools have very few specifications or pull requests, making their percentages unstable.
6. **Manual sample size:** Only selected examples were manually inspected. They illustrate possible patterns but do not establish population-wide frequencies.
7. **Task-text availability:** The original task-list text and extraction implementation were not available for the manual examples, limiting semantic validation of extracted references.

## 10. Conclusion

The RQ2 analysis finds that 34.27% of collected specifications have at least one recorded explicit code reference, while 80.42% of specification-touching pull requests also modify code.

OpenSpec has a substantially higher explicit code-link rate than most other tools, but this difference is closely associated with its task-derived reference extraction. Manual inspection further demonstrates that direct task-to-code references and specification/code co-change are not equivalent.

Overall, specification-to-code traceability should not be measured through a single indicator. Explicit references, code-file existence, and PR co-change provide complementary evidence about how specifications relate to implementation, each with its own limitations.
