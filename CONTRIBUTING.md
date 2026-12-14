# Contributing

This document defines the conventions for issue tracking, branches, commits, pull requests, and experiment documentation.

## 1. Issues

Use the following identifiers and GitHub labels:

| Type | Identifier | Label | Purpose |
|---|---|---|---|
| Epic | `EPIC-XXX` | `epic` | Major research or development objective |
| Experiment | `EXP-XXX` | `experiment` | Scientific investigation or hypothesis evaluation |
| Feature | `FEAT-XXX` | `feature` | New software functionality |
| Bug | `BUG-XXX` | `bug` | Correction of unintended behavior |
| Documentation | `DOC-XXX` | `documentation` | Documentation additions or revisions |
| Refactor | `REF-XXX` | `refactor` | Code restructuring without intended behavior changes |

**Title format:** `TYPE-XXX: Descriptive Title`

Example: `EXP-021: Evaluate Wavelet Denoising`

Assign the next unused sequential identifier within each type. Identifiers are repository-wide, independent of GitHub issue numbers, and must not be reused. Check existing issues (including closed issues) before assigning one. Link stories to their parent epic where applicable. Include an objective, scope, and acceptance criteria; experiments must also include a hypothesis and evaluation method.

Use additional labels for research phase (e.g., `preliminary`, `feature-engineering`) and technical domain (e.g., `preprocessing`, `motor-imagery`) as applicable.

## 2. Branches

**Format:** `<type>/<ID>-<short-description>`

Examples:

- `experiment/EXP-021-wavelet-denoising`
- `feature/FEAT-004-dataset-loader`
- `fix/BUG-001-incorrect-labels`
- `docs/DOC-001-update-dataset-guide`
- `refactor/REF-001-spectral-utilities`

Create branches from the latest `main`. Use one branch per issue by default. Merge completed work through a pull request and delete the branch after merging.

## 3. Commits

**Format:** `<type>(<ID>): <imperative description>`

| Type | Purpose |
|---|---|
| `feat` | Add functionality or experiment code |
| `fix` | Correct a defect |
| `docs` | Update documentation |
| `refactor` | Restructure code |
| `test` | Add or update tests |
| `results` | Record experimental results |
| `chore` | Maintenance, configuration, or dependencies |

Examples:

```text
feat(EXP-021): implement wavelet denoising
results(EXP-021): add spectral comparisons
fix(BUG-001): correct event label mapping
docs(EXP-021): document experimental findings
```

Keep commits focused and descriptions concise. Commit types describe the change, while the identifier references the associated issue. `results` is a project-specific extension to Conventional Commits.

## 4. Pull Requests

Use the associated issue title as the PR title. Summarize changes, verification, findings (if applicable), and limitations. Reference the actual GitHub issue number using `Closes #123` when the PR completes the issue, or `Refs #123` otherwise. Prefer squash merging into `main`, retaining the issue identifier in the final commit message.

## 5. Experiment Documentation

Store experiments under `experiments/<phase>/EXP-XXX_<short_name>/`:

```text
EXP-021_wavelet_denoising/
├── README.md          # Objective, hypothesis, methods, results, conclusions
├── run_experiment.py  # Reproducible entry point
├── config.yaml        # Analysis parameters
└── results/           # Selected figures and quantitative metrics
```

Record dataset version, subjects, parameters, software versions, and code revision. Document negative and inconclusive findings. Update the phase experiment registry before merging. Place reusable code in `src/`; do not commit raw datasets or large generated artifacts.
