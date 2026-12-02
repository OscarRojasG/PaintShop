# References

The PDFs of the papers are not distributed with the repository.

- **Stappert, Lutz, Brammer and Neumann (2026).** Solving the paint shop problem with flexible management of multi-lane
  buffers using reinforcement learning and action masking. *European Journal of Operational Research* 332(1), 52–65.
  [arXiv:2504.02644](https://arxiv.org/abs/2504.02644). Reference problem, instances and baselines (PPO with action
  masking; greedy and fill-rate greedy; Gurobi with their ILP and the ILP of Wu et al. 2021; MSA; SA). The supplementary
  material contains the per-group ARPD tables (Appendix F), the greedy heuristics (Appendix J) and an absolute anchor
  (Table H.1).
- **Lutz, Stappert et al. (2025).** Integrating human knowledge through action masking in reinforcement learning for
  operations research. *Computers & Industrial Engineering*. Replication package:
  [doi:10.6084/m9.figshare.33098051](https://doi.org/10.6084/m9.figshare.33098051) (per-instance results used in
  `notebooks/benchmark.ipynb`).
- **Epping, T. (2004).** *Color sequencing*. Dissertation (Dr. rer. nat.), Brandenburgische Technische Universität
  Cottbus, Faculty of Mathematics, Natural Sciences and Computer Science; advisor W. Hochstättler; oral examination
  28.10.2004. Chapter 6: color retrieval as multiple sequence alignment (MSA). Chapter 7: exact DP for the flexible
  storage and retrieval problem (state, duplicate detection, lane symmetry, forced greedy retrievals, fragmentation
  bound of Spieckermann, CRP upper bound). Chapter 8: rolling-horizon DP with operation B3 (one store and one
  retrieval per step), blocks of l/2 ∈ {3,5,7} cars, at most 50,000 states (adapted in `src/solvers/epping.cpp`).
- **Epping and Hochstättler (2003).** Retrieval-only DP (MSA), used as a baseline by Stappert et al.
- **Spieckermann et al.** Fragmentation lower bound for paint shop sequencing with buffers.
- **Chen et al. (2022, 2023).** Lane-assignment encodings with a genetic algorithm and a retrieval DP (GA-RDP), for
  closely related resequencing variants.
- **Wu et al. (2021).** ILP model, solved with Gurobi by Stappert et al.
- **Bysko (2020, 2024).** Control with an external signal; not directly comparable.
- **Xu and Zhou (2016).** Beam search for virtual resequencing (no physical buffer); not verified.
- **Boysen, Scholl and Wopperer (2012).** Resequencing of mixed-model assembly lines: survey and research agenda.
  *European Journal of Operational Research*.
