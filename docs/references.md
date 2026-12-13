# References

The PDFs of the papers are not distributed with the repository.

- **Stappert, Lutz, Brammer and Neumann (2026).** Solving the paint shop problem with flexible management of multi-lane
  buffers using reinforcement learning and action masking. *European Journal of Operational Research* 332(1), 52–65.
  [arXiv:2504.02644](https://arxiv.org/abs/2504.02644). Reference problem, instances and baselines (PPO with action
  masking; greedy and fill-rate greedy; Gurobi with their ILP and the ILP of Wu et al. 2021; MSA; SA). The supplementary
  material contains the per-group ARPD tables (Appendix F), the greedy heuristics (Appendix J) and an absolute anchor
  (Table H.1).
- **Stappert, Lutz, Goby and Neumann (2026).** Integrating human knowledge through action masking in reinforcement
  learning for operations research. *Computers & Industrial Engineering* 222, 112340. Replication package (B. Lutz,
  figshare, 2026): [doi:10.6084/m9.figshare.33098051](https://doi.org/10.6084/m9.figshare.33098051) (per-instance
  results used in `notebooks/benchmark.ipynb`, copied in `experiments/literature/lutz2025/`).
- **Epping, T. (2004).** *Color sequencing*. Dissertation (Dr. rer. nat.), Brandenburgische Technische Universität
  Cottbus, Faculty of Mathematics, Natural Sciences and Computer Science; advisor W. Hochstättler; oral examination
  28.10.2004. Chapter 6: color retrieval as multiple sequence alignment (MSA). Chapter 7: exact DP for the flexible
  storage and retrieval problem (state, duplicate detection, lane symmetry, forced greedy retrievals, fragmentation
  bound of Spieckermann, CRP upper bound). Chapter 8: rolling-horizon DP with operation B3 (one store and one
  retrieval per step), blocks of l/2 ∈ {3,5,7} cars, at most 50,000 states (adapted in `src/solvers/epping.cpp`).
- **Epping and Hochstättler (2003).** Sorting with line storage systems. *Operations Research Proceedings 2002*,
  235–240. Retrieval-only DP (MSA), used as a baseline by Stappert et al.
- **Spieckermann, Gutenschwager and Voß (2004).** A sequential ordering problem in automotive paint shops.
  *International Journal of Production Research* 42, 1865–1878. Retrieval-only (branch and bound); fragmentation
  lower bound (also in Spieckermann 2002, cited by Epping).
- **Wu, Ding and Shi (2021).** *Computers & Industrial Engineering* 152. Store-then-retrieve ILP; solved with Gurobi
  by Stappert et al.

Related work checked in the literature search of 2026-12-02 (classified by the variant of Stappert et al.:
retrieval-only, store-then-retrieve, flexible). Only Epping (2004) and Stappert et al. address the flexible variant
with the number of color changes as the objective.

- Retrieval-only: **Hong, Han, Choi and Lee (2018).** Accelerated dynamic programming algorithms for a car
  resequencing problem in automotive paint shops. *Applied Mathematical Modelling* 64, 285–297.
- Store-then-retrieve (fill, then release): **Ding and Sun (2004)**, *IJPR* 42(8) (ILP, greedy heuristics);
  **Sun, Fan, Shao and Zhou (2015)**, A colour-batching problem using selectivity banks in automobile paint shops,
  *IJPR* 53, 1124–1142 (arraying and shuffling heuristics); **Sun and Han (2017)**, *Journal of Manufacturing Systems*
  44, 42–52; **Leng et al. (2020, 2023)**, *J. Manuf. Syst.* 56 and *IJPR* 61(15) (RL for retrieval, greedy storage,
  non-uniform costs); **Huang et al. (2025)**, *IJPR* 63(7) (RL). Represented in Stappert et al. by the fill-rate
  greedy, the alternated greedy storage + RL retrieval and Gurobi with the ILP of Wu et al.
- Flexible but online, with the timing of the operations external: **Bysko, Krystek and Bysko (2020)**, Automotive
  paint shop 4.0, *C&IE* 139, 105546; **Bysko, Krystek and Świerniak (2024)**, Nash equilibrium as a tool for the Car
  Sequencing Problem 4.0, *Journal of Intelligent Manufacturing* 35, 1037–1053 (read in full): online, only the
  current and the next car are known; objective = color changes not coinciding with a periodic cleaning (every 7
  cars) plus a synchronization index; weighted scoring rules per lane combined through Nash equilibria of 2-player
  matrix games; weights "chosen arbitrarily"; one 5x5 buffer, 6 colors, private data, no comparison with other
  methods. Not adapted: the information model, the objective and the timing differ, and the method is a weighted
  rule-based heuristic with untuned weights.
- Other problems: **Ko, Han and Choi (2016)**, Paint batching problem on M-to-1 conveyor systems, *C&OR* 74,
  118–126; **Boysen and Zenker (2013)**, *C&OR* 40(1) (car resequencing with selectivity banks, fill and release);
  **Taube and Minner (2018)**, *Omega* 78 (supplier side); **Karrenbauer, Kuhn, Mehlhorn and Rinaldi (2025)**,
  arXiv:2507.17422 (online multi-objective control of the Ford Saarlouis body buffer; rules; no algorithmic
  baseline); **Guo and Côté (2026)**, arXiv:2609.09602 (mix bank with return lane; makespan; branch-and-price + CP).
- Virtual resequencing (no physical buffer): **Xu and Zhou (2016)**, A virtual resequencing problem in automobile
  paint shops, *Proc. IEEM 2015*, 71–80 (four heuristics; beam search the best); **Epping, Hochstättler and Oertel
  (2004)**, *Discrete Applied Mathematics* 136, 217–226 (paint shop problem for words).
- Survey: **Boysen, Scholl and Wopperer (2012).** Resequencing of mixed-model assembly lines: survey and research
  agenda. *European Journal of Operational Research* 216(3).

Correction (2026-12-02): an earlier version of this file cited "Chen et al. (2022, 2023), GA-RDP" for the
lane-assignment encoding; no such work could be found, and it was removed.

Correction (2026-12-11, checked against Crossref and DataCite): the action-masking paper of the C&IE was cited as
"Lutz, Stappert et al. (2025)"; its authors are Stappert, Lutz, Goby and Neumann, and it is from 2026, like its
replication package. "Bysko and Krystek (2020)" lacked its third author, Szymon Bysko.
