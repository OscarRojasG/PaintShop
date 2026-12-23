"""Generates the tables, the data of Figure 2 and the numbers quoted in the paper from the results in experiments/.

Usage: python scripts/paper/make_paper.py [--out DIR]   (default DIR: build/paper)

Writes DIR/tables/*.tex (the rows of the tables of the paper and of its Supplementary Material),
DIR/figures/data/*.dat (the curves of Figure 2) and DIR/numbers.txt (every other number quoted in the text, by
section). One module per section of the paper: methodology, calibration, benchmark, quality_time, scalability,
ablation and flow.
"""
import argparse
from pathlib import Path

import ablation
import benchmark
import calibration
import flow
import methodology
import quality_time
import scalability
from common import Numbers


def main():
    parser = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parents[2] / "build" / "paper",
                        help="output directory (default: build/paper)")
    out = parser.parse_args().out
    tables, figures, num = {}, {}, Numbers()

    methodology.run(num)
    calibration.run(tables, num)
    benchmark.run(tables, num)
    quality_time.run(figures, num)
    scalability.run(tables, num)
    ablation.run(tables, num)
    flow.run(tables, num)

    for folder, files in [(out / "tables", tables), (out / "figures" / "data", figures)]:
        folder.mkdir(parents=True, exist_ok=True)
        for name, text in files.items():
            (folder / name).write_text(text)
    (out / "numbers.txt").write_text(num.text())
    print(f"{len(tables)} tables, {len(figures)} figure data files and numbers.txt written to {out}")


if __name__ == "__main__":
    main()
