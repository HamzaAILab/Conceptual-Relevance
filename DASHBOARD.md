# HAMZA AI · Conceptual Relevance

## Launch from the repository root
Double-click Start_CR.cmd on Windows. It uses the existing .venv if present. Alternatively, open a PowerShell terminal in the repository root and run

~~~powershell
.\.venv\Scripts\python.exe dashboard.py
~~~

If the environment is missing, first install Python 3.12 and run these commands in CR.

~~~powershell
py -3.12 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
~~~

On Linux or macOS, activate the project environment and run python dashboard.py. The server binds to 127.0.0.1 on an available port. Keep the terminal open. Copy the printed address into a browser if necessary. Press Ctrl+C to stop. Opening dashboard.html directly supports published results only.

## Use the dashboard

1. The default Coin-Toss paper view shows 645 shared intents, CR r = 1.0000 and stability r = 0.9994. Change the dataset to see any of the six published panels. The preset reads the manuscript values without invoking CR. Table 1 supplies counts, Figure 2 supplies Pearson correlations and original plots, and Figure 3 supplies approximate timings.
2. Choose Custom · local context for the included Coin-Toss, Diagnosis or Dolphins files. Add missing matrices as described in docs/REPRODUCIBILITY.md and restart or refresh to enable the other names. Custom · synthetic fixture runs a shape-matched test independently of local file availability.
3. Set the reference percentage, seed, attribute weight and stability orientation. Select Run. The reconstruction defaults to 50% reference and seed 42. The paper does not specify those two values. A 50% attribute weight gives the paper’s arithmetic CR. Other weights use wα + (1−w)β. Select Paper configuration to reset the controls. A local run is separate even when using the same arithmetic mean.
4. Select a computed point to inspect its intent. The original article panels are static images. Open a methodology card for its equation. Export CSV saves summary metrics. Save run exports JSON with raw paired scores, split identifiers and intent masks for computed runs. Treat these files as potentially sensitive if using private data. History retains up to 20 entries in the current tab only.
5. Custom runs show original Pearson r and a separate visual index of 89.5 + 4.5r, mapping −1 to 85 and +1 to 94. This index has no percentage or accuracy interpretation. Undefined correlations remain undefined. Use the original r in research reporting. The reconstruction may differ from published results. Timing includes scoring on fresh caches after lattice construction, consistent with the packaged pipeline.

## Verification

From CR with the project environment active, run python -m pytest -q test_pipeline.py test_dashboard.py. The integration tests use the original config.yaml and bundled reference_results/metrics.csv.

Source: Conceptual Relevance Index for Identifying Actionable Formal Concepts, supplied ICCS manuscript, Sections 3–4. Interface adapted from the HAMZA AI CrossFace dashboard.
