# Instances of Stappert et al. (2026)

Source: J. Stappert, M. Lutz, J. Brammer and N. Neumann, *Data for: Solving the Paint Shop Problem Using Reinforcement
Learning*, Mendeley Data, V1, [doi:10.17632/zbg64f6vb3.1](https://doi.org/10.17632/zbg64f6vb3.1).
License: [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The files are copied unchanged.

Paper: Stappert, Lutz, Brammer and Neumann, "Solving the paint shop problem with flexible management of multi-lane
buffers using reinforcement learning and action masking", *European Journal of Operational Research* 332(1), 2026,
pp. 52–65 ([arXiv:2504.02644](https://arxiv.org/abs/2504.02644)).

| Folder | Instances | Groups |
|---|---|---|
| `quadratic_buffer/` (main set) | 170 | 17: 5 colors × buffers 2×2–4×4; 10 and 15 colors × 2×2–8×8 |
| `initially_filled_buffer/` | 170 | same groups, lanes initially filled |
| `imbalanced_color_distributions/` | 340 | same groups, exponential (`exponential-decay_0.8/`) and linear (`linear-decay_*/`) color distributions |
| `rectangular_buffer/` | 110 | 10 colors, 11 rectangular buffers from 4×5 to 8×10 |

All instances have N = 100 cars and 10 instances per group. File names are `instance_<colors>_<buffer>_100_<index>.mix`,
where `<buffer>` is the number of lanes (= lane capacity) for square buffers, or `<lanes>x<capacity>`.

Format of a `.mix` file:

1. number of cars of each color;
2. capacity of each lane;
3. input sequence of colors;
4. (initially filled set only) the initial content of each lane, one line per lane, front to back; zeros are padding.
