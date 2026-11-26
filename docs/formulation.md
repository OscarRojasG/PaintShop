# Problem formulation

Paint shop problem with a multi-lane FIFO buffer, **fully flexible** variant (Stappert et al., EJOR 2026): at every
step, either a car is stored or a car is retrieved, in any order.

## Data

- Input sequence s₁, …, s_N, where car u has color c(u) ∈ {1, …, C}. In the benchmark, N = 100 and C ∈ {5, 10, 15}.
- L FIFO lanes; lane i has capacity W_i (square buffers L×W from 2×2 to 8×8, and rectangular buffers).
- Optionally, the initial content of each lane (initially filled set).

## Decisions

- A sequence of operations o₁, …, o_T, with T = 2N plus the number of cars initially in the buffer, where
  o_t ∈ {G_i, S_i : i = 1..L}:
  - G_i stores the next car of the input sequence at the back of lane i;
  - S_i retrieves the car at the front of lane i and sends it to the paint shop.
- Equivalently: the lane a(u) ∈ {1..L} of every car, plus the retrieval schedule (which front leaves and when,
  interleaved with the stores).
- The result is the output sequence y₁, …, y_N.

## Constraints

1. Every car passes through the buffer (no bypass).
2. G_i is feasible only if cars remain in the input and lane i holds fewer than W_i cars.
3. S_i is feasible only if lane i is not empty.
4. FIFO: within a lane, cars leave in the order they entered. The output is therefore a merge of the L lane
   subsequences, subject to the capacities at every moment.
5. The process ends when every car has left the buffer.

## Objective

Minimize the number of color changes in the output; the first car counts as a change (as in the authors' code):

```
min  Σ_{k=1..N} 1[ c(y_k) ≠ c(y_{k−1}) ],   with c(y_0) = none
```

## Structural property

If the front of some lane has the color of the last car that left, retrieving it is optimal (proved by Stappert et
al.). All our methods apply these retrievals as forced moves. The exact solver confirms it: with and without forcing
them (`exact --no-greedy`) it finds the same optimum.

## Lower bound used by the beam search and the A*

Fragmentation bound (Spieckermann; Epping 2004, Lemma 7.1): for every color c, the maximum over lanes of the number of
blocks of c in the lane (two blocks of the same color separated by another color in a FIFO lane cannot leave in the
same run), plus one for every color that only remains in the input and differs from the current color.
