# Conceptual Relevance (CR) for formal concepts

Reconstruction of *Conceptual Relevance Index for Identifying Actionable Formal Concepts* from the supplied ICCS manuscript. See [BLUEPRINT.md](../BLUEPRINT.md) for the mathematical specification and manuscript page references. This package computes CR and exact stability independently on two disjoint object partitions. It includes runnable experiments, a Movies example and saved outputs.

**Replication status.** Three public contexts match the full dimensions and lattice counts in Table 1. Their historical partitions are unknown. The measured results below use seed 42 and a 50/50 row split. The manuscript’s Figure 2 values are included for comparison. No original source code or historical timing routine was recovered.

| Context | Full lattice | Shared here / paper | CR r here / paper | Intentional stability r here / paper |
|---|---:|---:|---:|---:|
| Coin-Toss | 913 | 627 / 645 | 0.7654 / 1.0000 | 0.6464 / 0.9994 |
| Diagnosis | 88 | 88 / 81 | 1.0000 / 0.9997 | 0.5152 / 0.9831 |
| Dolphins | 282 | 23 / 16 | 0.9420 / 1.0000 | 0.4566 / 0.8352 |

The discrepancies remain unresolved. The split, source versions, treatment of extremal concepts and stability orientation are factors to check. The diagnostic extensional score is kept separate. This run does not reproduce the paper’s speed advantage on all datasets. Correlation assesses association, not absolute agreement.

## Run on Windows in VS Code

Extract the ZIP first. Open the repository folder containing config.yaml in VS Code. In a PowerShell terminal with Python 3.12 installed, run the following. No environment activation or Graphviz executable is needed.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe test_pipeline.py
.\.venv\Scripts\python.exe -m src.train --out outputs/my_run
.\.venv\Scripts\python.exe -m src.train --dummy --out outputs/my_dummy
~~~

## Run on Linux or macOS

~~~bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python test_pipeline.py
python -m src.train --out outputs/my_run
python -m src.train --dummy --out outputs/my_dummy
~~~

The suite checks Eq. 3 against 5/8 and Eq. 4 against 3/8 for the Figure 1 concept. It verifies CR = 1/3, all generators and both stability orientations against enumeration on small contexts. The original Concepts 0.7.11 is used for independent checks of all closed intents and cover edges on four contexts. The test adds a temporary MutableSet alias for modern Python and transposes the relation for efficient dual enumeration. Production uses Python integer masks, with no dependency on legacy library internals.

## Experiments and checkpoints

Use the same Python interpreter as above. Run the modules from the project root.

~~~bash
python -m src.train --only Diagnosis Dolphins --out outputs/subset
python -m src.train --only Diagnosis Dolphins --out outputs/subset --resume
python -m src.evaluate outputs/subset
~~~

- The default run processes available files and explicitly lists missing ones. Use separate output directories for different runs. Reusing a directory replaces results for selected datasets. The manifest controls which panels are shown.
- Experiment I pairs identical intents across complete local lattices. It retains the top and bottom if shared. Both arithmetic CR and Eq. 3 are primary. Eq. 4 is diagnostic. Repeated scores retain their multiplicities.
- Experiment II measures subsequent fresh scoring passes with perf_counter, excluding input, lattice construction, matching and plotting. Each side has a new cache per pass. Sorted intent masks determine traversal. The recurrence subtracts counts of all distinct strict descendants, avoiding exponential enumeration of object subsets. This changes timing relative to a brute-force implementation. Hardware and cache policy matter.
- The configuration sets the number of timing passes, lattice safety limit, seed, reference fraction and source paths. The target array is used only in reporting. Resume validates source, environment, settings, input hash and partition IDs before reusing completed method files. It still rebuilds the lattices.
- Full lattices and minimal blocker families can grow rapidly. The concept cap stops oversized lattices. It does not cap intermediate generators. Materializing the entire powerset is reserved for tiny verification cases.
- Dummy mode uses repeated binary prototypes at all six published shapes to bound runtime. It checks pipeline behavior only. A constant score vector yields an undefined correlation recorded as nan.

## Outputs

The included [public run](../reference_results/metrics.csv) is separate from any synthetic checks. Inspect the public [paired comparison](../reference_results/comparison.csv), [scatter plots](../reference_results/figure2.png) and [timing panels](../reference_results/figure3.png).

| File | Contents |
|---|---|
| manifest.json and run.log | Environment, settings and coverage |
| table1.csv | Measured dimensions, full lattice and shared intent counts |
| metrics.csv | Eq. 9 Pearson r, Eq. 10 seconds per concept and total scoring time per pass |
| comparison.csv | Measured minus published correlations and counts, measured and approximate paper timings for supplied files |
| figure2.png and figure3.png | Measured scores with fitted lines and mean times. Missing contexts have empty panels. |
| Dataset folders | Split IDs, input hash, ordered attributes, extent sizes, paired CSVs and JSON checkpoints. CR values are ordered score, alpha, beta, generator count. |

## Data provenance and extending the run

The three unchanged .ctx files come from [conexp-clj testing-data](https://github.com/tomhanika/conexp-clj/tree/a96a0af8dffee8a01fccb39262d7efb4e197cc55/testing-data), cited in §4.1 of the manuscript. See data/UPSTREAM-LICENSE.txt for the repository license and data/SHA256SUMS for file hashes. Movies.csv is transcribed from Fig. 1. The upstream Dirichlet-1 and Dirichlet-2 matrices were 198 × 10 and 200 × 15, respectively. Neither matches Table 1.

For a six-context run, supply the following matrices in data and repeat the public command. Use a new output directory. Do not use synthetic fixtures in place of these inputs.

| Filename | Required shape | Expected lattice |
|---|---:|---:|
| Dirichlet.ctx | 2000 × 15 | 18166 |
| LinkedIn.ctx | 1269 × 34 | 4847 |
| PediaLanguages.ctx | 316 × 169 | 188 |

Use UTF-8 Burmeister B files or change the file entry to a labelled CSV with an ID column followed by binary feature columns, as in Movies.csv. Keep ordering and repeated incidence patterns. For alternative input folders use --data. For original partitions add a split field to the corresponding dataset entry in config.yaml pointing to a JSON file relative to the data directory. Its reference and test arrays must contain each object ID as a string exactly once across both lists. The supplied outputs/my_run/Diagnosis/split.json illustrates the format.

The reported paper values are transcribed from Table 1 and Figs. 2–3 of the supplied manuscript. Figure 3 timings are visual estimates, not raw observations. See the blueprint for the full derivation and the inconsistencies in the Movies example.
