---
type: eval-plan
project: <project-name>
date: YYYY-MM-DD
---
# Eval plan: <AI feature>

**Good output means:** <observable properties>
**Must never:** <unsafe / costly / embarrassing outcomes>
**Budgets:** latency p95 <…> · cost per request <…>

## Cases (stored in `evals/<file>`)
| Group | Count | Examples |
|---|---|---|
| Typical | | |
| Edge (empty, long, ambiguous) | | |
| Adversarial (injection, off-topic) | | |
| Past production failures | | |

## Graders
- Code-based: <schema / regex / tool-call assertions>
- Model-based: <rubric; which model; human spot-check rate>

## Thresholds
- Regression set: ≥ <…>% to merge · Capability set: track trend

## Results log
| Date | Model / prompt version | Pass % | p95 latency | Cost | Notes |
|---|---|---|---|---|---|
