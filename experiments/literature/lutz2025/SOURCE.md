# Results published by Stappert, Lutz, Goby and Neumann (2026)

Source: replication package of M. Stappert, B. Lutz, N. Goby and D. Neumann, "Integrating human knowledge through
action masking in reinforcement learning for operations research", *Computers & Industrial Engineering* 222 (2026),
112340, [doi:10.1016/j.cie.2026.112340](https://doi.org/10.1016/j.cie.2026.112340). The package is B. Lutz,
"Replication Package of [that title]", figshare, 2026,
[doi:10.6084/m9.figshare.33098051](https://doi.org/10.6084/m9.figshare.33098051).
License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Only the four result files of the paint shop
experiments are copied here, unchanged; the code of the package is not included. The folder keeps its first name,
`lutz2025`, because other files refer to it by that name; the article and the package are from 2026.

The instances are the 170 instances of the main set (`instances/stappert2026/quadratic_buffer/`), byte for byte.

- `ps_results_per_instance.csv`: one row per instance (10 rows per group, instances 0..9 in order). The values are
  **rewards** (1 for every car that leaves without a color change), so color changes = 100 − value. Columns: RL with
  different action masks (`inv_gr_ft_gs` = all masks), `Greedy`, `SA` (a group mean, not a per-instance value) and
  `gurobi_reward`.
- `ps_results_{5,10,15}_colors.csv`: group means, in color changes.

Their model was checked against ours in their code (`Eval_Model.py`): retrieval from the front of a lane, a change
whenever the color differs, the first car counts as a change, and greedy retrievals forced by a mask.
