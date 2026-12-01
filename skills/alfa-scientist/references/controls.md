# Controls and common traps

| Trap | What it looks like | Control |
|------|--------------------|---------|
| Confounding / Simpson's paradox | Pooled rate favours A, but within every group B is better | Stratify by each candidate confounder; compare within strata; report both |
| Selection bias / survivorship | Only successful cases, finished users, or published items are in the data | Ask how rows entered the dataset; look for the missing population |
| Regression to the mean | Extreme groups "improve" after an intervention | Compare with an untreated group selected the same way |
| Multiple comparisons / forking paths | One of many tested metrics is significant | Count tests; Bonferroni/Holm or held-out confirmation |
| Leakage | Model or rule uses information from the future or from the label | Check feature timing; validate on a strict time split |
| Base-rate neglect | Rare-event detector looks accurate | Compute precision at the true base rate |
| Small samples | Large effect from few units | Confidence interval; permutation test |
| Structure artefacts | A pattern appears in any text/sequence of the same shape | Circular-shift or shuffle control that preserves structure |
| Measurement change | Metric definition or instrument changed mid-series | Look for breakpoints; ask what changed |
| Reverse causation | Outcome drives the "cause" | Time order; instrument; natural experiment |
| Novelty illusion | "First ever" finding | Search prior literature and project history before claiming |

## Choosing a null control
- Labels exchangeable under H0 -> shuffle labels (permutation test).
- Order or position matters (text, time series) -> circular shift: rotate one
  series against the other so local structure is kept but alignment is broken.
- Grouped data -> permute within groups.

## Effect size reporting
- Difference in rates or means with a 95% interval (bootstrap if unsure).
- Ratio statistics: also report absolute numbers.
