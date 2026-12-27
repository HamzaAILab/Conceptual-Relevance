# CR — Conceptual Relevance Index

**Hamza AI Lab** · Mohamed Hamza Ibrahim

## Overview & Abstract

[Conceptual Relevance Index for Identifying Actionable Formal Concepts](https://doi.org/10.1007/978-3-030-86982-3_9), published in *Graph-Based Representation and Reasoning*, ICCS 2021, LNCS 12879, pp. 119–126, introduces the Conceptual Relevance (CR) index.

**Abstract**

A formal concept can contain attributes that contribute little to its meaning. The Conceptual Relevance index combines two signals. The first measures the proportion of attributes whose removal changes the extent. The second counts minimal generators, the smallest sets under inclusion that recover the entire intent by closure. The algorithm derives these generators from differences between an intent and the intents of its immediate upper covers. The study compares CR with stability by measuring how consistently each method scores concepts shared across two disjoint sets of objects.

## Experimental Results & Key Figures

The study evaluates Dirichlet, Coin-Toss, LinkedIn, Diagnosis, PediaLanguages and Dolphins. The figures below come from the authors’ ICCS manuscript. Select a figure to view it at full resolution.

<table>
<thead><tr><th width="55%">Published figure</th><th width="45%">Experiment and main published finding</th></tr></thead>
<tbody>
<tr>
<td width="55%" align="center"><strong>Figure 2</strong><br><a href="docs/published-figure-2.png"><img src="docs/published-figure-2.png" alt="Reference and test scores for CR and stability on six datasets" width="450"></a></td>
<td width="45%" valign="top"><strong>Agreement across object partitions</strong><br><br>Each point represents a pair of concepts with the same intent. The paper reports a higher Pearson correlation for CR on all six contexts.<br><br>On LinkedIn, the reported correlations are 0.9967 for CR and 0.8491 for stability. On PediaLanguages, they are 0.9675 and 0.6254. On Dolphins, they are 1.0000 and 0.8352.<br><br>Pearson correlation measures linear association. It does not establish that paired scores are equal.</td>
</tr>
<tr>
<td width="55%" align="center"><strong>Figure 3</strong><br><a href="docs/published-figure-3.png"><img src="docs/published-figure-3.png" alt="Mean time per shared concept in seconds" width="450"></a></td>
<td width="45%" valign="top"><strong>Time per shared concept</strong><br><br>The paper reports lower mean scoring time for CR in all six contexts. The dashboard displays approximate timings read from these bars. Custom runs measure elapsed time locally.</td>
</tr>
</tbody>
</table>

**Reproducibility.** This Python reconstruction includes three public contexts with matching lattice sizes. The original row partitions and three input matrices remain unavailable. The [computed results](reference_results/comparison.csv) differ from the paper, including the runtime comparison on Diagnosis and Dolphins. See the [reproducibility notes](docs/REPRODUCIBILITY.md) and [methodology blueprint](BLUEPRINT.md).

## Running the Dashboard

Install [Python 3.12](https://www.python.org/downloads/) and download or clone the repository.

```bash
git clone https://github.com/HamzaAILab/Conceptual-Relevance.git
cd Conceptual-Relevance
```

**Windows (PowerShell)**

```powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe dashboard.py
```

**Linux or macOS**

```bash
python3.12 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python dashboard.py
```

The dashboard opens in your browser with the Coin-Toss paper preset. Keep the terminal open and press **Ctrl+C** to stop the server. On Windows, you can also double-click **Start_CR.cmd** after installation.

[![HAMZA AI dashboard with published Coin-Toss results](docs/dashboard.png)](docs/dashboard.png)

**Paper configuration** displays the reported values directly. **Custom · local context** recomputes scores from the included Coin-Toss, Diagnosis or Dolphins files. Synthetic fixtures cover all six matrix shapes. Use raw Pearson correlations for analysis. The separate 85–94 display index is a linear transformation with no accuracy interpretation.

For controls and exports, see [DASHBOARD.md](DASHBOARD.md) and the [Windows and VS Code guide](docs/CR_VSCode_Guide.docx).

## Reproducing the Experiments

With the virtual environment active, run the following from the repository root.

~~~bash
python -m pytest -q
python -m src.train --out outputs/my_run
python -m src.train --dummy --out outputs/my_dummy
~~~

The runner writes paired scores, timings, partition IDs and regenerated plots. The [reference results](reference_results) preserve one seeded run for comparison.

## How to Cite

Ibrahim, M.-H., Missaoui, R., & Vaillancourt, J. (2021). Conceptual Relevance Index for Identifying Actionable Formal Concepts. In *Graph-Based Representation and Reasoning*, ICCS 2021, LNCS 12879, 119–126. https://doi.org/10.1007/978-3-030-86982-3_9

```bibtex
@inproceedings{ibrahim2021conceptual,
  author    = {Ibrahim, Mohamed-Hamza and Missaoui, Rokia and Vaillancourt, Jean},
  title     = {Conceptual Relevance Index for Identifying Actionable Formal Concepts},
  booktitle = {Graph-Based Representation and Reasoning},
  series    = {Lecture Notes in Computer Science},
  volume    = {12879},
  pages     = {119--126},
  publisher = {Springer},
  year      = {2021},
  doi       = {10.1007/978-3-030-86982-3_9},
  url       = {https://doi.org/10.1007/978-3-030-86982-3_9}
}
```
