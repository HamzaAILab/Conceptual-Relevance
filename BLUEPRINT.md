# Reconstructing the Conceptual Relevance index

**Methodology and implementation notes**

Source: *Conceptual Relevance Index for Identifying Actionable Formal Concepts*, ICCS 2021, [published chapter](https://doi.org/10.1007/978-3-030-86982-3_9), author manuscript, 17 PDF pages. Page numbers, equations, algorithms, figures and references below refer to this copy. The bibliography ends on p. 17. There is no appendix in the file.

**What can be recovered.** The paper specifies the CR score, both stability definitions, the comparison protocol and the published correlations. It does not identify the exact input snapshots, row partitions or stability implementation. An implementation can verify the mathematics independently. Matching the historical experiments requires resolving these gaps. Published values will be comparison targets only.

## 1. Environment and dependencies

| Component | Reported in §4.1, pp. 11–12 | Proposed reconstruction |
|---|---|---|
| FCA | Python extension to Sebastian Bank’s [Concepts 0.7.11](https://pypi.org/project/concepts/0.7.11/) | The tests check the bit-mask implementation against this release. |
| Runtime | Python version unspecified | Python 3.12 with pinned dependencies. |
| Numerical analysis and output | No additional versions specified | NumPy for Boolean matrices and permutations, SciPy for an independent Pearson check, Matplotlib for figures, PyYAML for settings, pytest for verification. Standard library for timing, CSV, hashes and logs. |
| Hardware | Intel Core i7 at 2.6 GHz, 16 GB RAM, macOS Mojave | Single CPU process for timing. Record actual CPU, OS, memory, interpreter and package versions. No GPU dependency. |

This is deterministic concept scoring once the data and split are fixed. There are no neural layers, fitted weights, training loss, optimizer, learning rate, batches, epochs, early stopping or validation set. The activation function is a fixed arithmetic mean. The execution loop will checkpoint experiment progress.

## 2. Inputs and data pipeline

### Reference dimensions

Table 1 (p. 11) gives full-context dimensions, lattice size and the number of shared intents after splitting. Treat these as separate checks. The Movies example is a seventh context for verification only.

| Dataset | Binary matrix shape | Full lattice size | Shared intents n | Meaning and manuscript reference |
|---|---:|---:|---:|---|
| Dirichlet | 2,000 × 15 | 18,166 | 2,903 | Dirichlet-generated context [8] |
| Coin-Toss | 793 × 10 | 913 | 645 | Indirect coin-toss generator [9] |
| LinkedIn | 1,269 × 34 | 4,847 | 1,473 | Computing professionals and experience or skills [19] |
| Diagnosis | 120 × 17 | 88 | 81 | Symptoms and diagnostic information [7] |
| PediaLanguages | 316 × 169 | 188 | 22 | Countries and official languages [16] |
| Dolphins | 62 × 62 | 282 | 16 | Dolphin association network [14] |

The manuscript points to [conexp-clj testing data](https://github.com/tomhanika/conexp-clj/tree/dev/testing-data), [ICFCA web datasets](http://icfca2012.markuskirchberg.net/index.php?page=webDataSets), the [formal context generator](https://github.com/maximilian-felde/formal-context-generator) and [Newman’s network collection](http://www-personal.umich.edu/~mejn/netdata/) (§4.1, footnotes 2–4). These are historical leads. Individual files, revisions and availability remain unverified.

### Processing sequence

1. Prefer original binary contexts. Proposed formats are Burmeister CXT and labelled binary CSV. Preserve column order, distinct object IDs and repeated incidence patterns. Reject missing or ambiguous cells. Store source, checksum and conversion decisions. Do not silently drop rare attributes, objects or extremal concepts.
2. Represent incidence as `incidence` of shape $(g,m)$ with $g=|G|$, $m=|M|$. Store object and attribute labels separately. Use bit masks for derivations. A concept has an extent mask of local row width and an intent mask of common column width. Verify the full lattice size separately from scoring.
3. Split **rows only** into $K_R=(G_1,M,I_1)$ and $K_T=(G_2,M,I_2)$ with $G_1\cap G_2=\varnothing$, $G_1\cup G_2=G$ and $I_i=I\cap(G_i\times M)$. Shapes are $(g_R,m)$ and $(g-g_R,m)$. Use saved object IDs when available. Proposed fallback is one seeded permutation per dataset, seed 42, first $\lfloor g/2\rfloor$ rows as reference and remainder as test. Save both ID lists. No split search to match the paper.
4. Construct each complete subcontext lattice independently. Intersect their intent keys, sort deterministically and retrieve paired concepts $c_r,c_t$ with $B_r=B_t$. Their extents may differ. Use covers from each complete local lattice, even when a cover has no match across splits.
5. For each index independently, store $n=|S_r|=|S_t|$ paired scores in an $(n,2)$ array, columns reference and test. Keep a parallel timing array and the intent keys. Never correlate CR with stability across the same split.

## 3. Mathematical specification and variable map

### FCA primitives · Definitions 1–6, pp. 5–6

$K=(G,M,I)$ maps to `context`, `objects`, `attributes`, `incidence`. For $c=(A,B)$ use `concept`, `extent`, `intent`.

$$
A'=\{m\in M\mid \forall g\in A, (g,m)\in I\},\qquad
B'=\{g\in G\mid \forall m\in B, (g,m)\in I\}.
$$

Use `derive_attributes` and `derive_objects` respectively. Empty inputs derive to the whole opposite universe. Double derivation gives `close_objects` or `close_attributes`. Require $A'=B$ and $B'=A$, hence $A''=A$ and $B''=B$. Separate closed sets alone do not establish the pairing.

**Eqs. (1)–(2).** Eq. (1) runs beyond the printed margin. The following reconstructs Definition 3 using strict intermediates to exclude endpoints.

$$
c_1\prec c_2 \iff A_1\subsetneq A_2\quad\text{and }
\nexists c_3\in C: A_1\subsetneq A_3\subsetneq A_2. \tag{1}
$$
$$
A_1\subseteq A_3\subseteq A_2 \iff B_1\supseteq B_3\supseteq B_2. \tag{2}
$$

Here strict order means $A_1\subsetneq A_2$. Store immediate upper and lower neighbors as $U(c)$ and $L(c)$ in `upper_covers` and `lower_covers`. The faces are $f_{int}(c,c_u)=B\setminus B_u$ and $f_{ext}(c,c_l)=A\setminus A_l$, stored in `intent_faces` and `extent_faces`. Only upper faces enter CR.

A generator $h\subseteq B$ satisfies $h''=B$. The family `minimal_generators` is $H_c=\{h\subseteq B:h''=B,\ \nexists k\subsetneq h, k''=B\}$. Minimality is by inclusion, not minimum cardinality.

### Stability · Definition 7, p. 6

$$
\sigma_{in}(c)=\frac{|\{e\in\mathcal P(A):e'=B\}|}{2^{|A|}}
=\frac{|\{e\in\mathcal P(A):e''=A\}|}{2^{|A|}}. \tag{3}
$$
$$
\sigma_{ex}(c)=\frac{|\{e\in\mathcal P(B):e'=A\}|}{2^{|B|}}
=\frac{|\{e\in\mathcal P(B):e''=B\}|}{2^{|B|}}. \tag{4}
$$

Use `stability_in` for the main comparison as explicitly specified in §4.1. Keep `stability_ex` as a separately labelled diagnostic. Include empty and full subsets. For tiny contexts enumerate subsets directly.

**Proposed exact acceleration for Eq. (3).** In increasing extent size, compute an integer count $D(c)=2^{|A|}-\sum_{d:\,A_d\subsetneq A}D(d)$, then return $D(c)/2^{|A|}$. Every subset of $A$ has a unique closed extent contained in $A$, so these classes partition the powerset. Count every strict descendant once, including indirect descendants. Use arbitrary-precision integers and avoid dense all-pairs storage. The dual recurrence uses strict subintents. This derivation preserves the score but changes runtime relative to exhaustive enumeration. The paper cites [20,23] without specifying the timed routine.

### Conceptual Relevance · Definitions 8–9, pp. 7–9

For $m\in B$, the relevance predicate `is_relevant` and its generator check are

$$
(B\setminus\{m\})'\ne A \quad\text{and}\quad \forall h\in H_c,\ m\in h. \tag{5}
$$

Compute the deletion test directly in the local context. Verify agreement with membership in every minimal generator on small examples. Never mutate the context during scoring.

$$
CR_{in}(c)=F(\alpha_{in}(c),\beta_{in}(c)). \tag{6}
$$
$$
\alpha_{in}(c)=
\begin{cases}
\dfrac{|\{m\in B:(B\setminus\{m\})'\ne A\}|}{|B|} & B\ne\varnothing,\\
0 & \text{otherwise}.
\end{cases} \tag{7}
$$
$$
\beta_{in}(c)=
\begin{cases}
\dfrac{|H_c|}{2^{|B|}-2} & |H_c|>1\ \text{and}\ |B|>1,\\
0 & \text{otherwise}.
\end{cases} \tag{8}
$$

Map these quantities to `cr_in`, `activation`, `alpha_in`, `beta_in`, `relevant_count` and `generator_count`. Experiments use $F(a,b)=(a+b)/2$. The subtraction of two is outside the exponent. A single generator contributes zero to $\beta$.

**Algorithm 1 · Minigen (p. 8)**

1. Initialize $H_c=\varnothing$. For each immediate upper cover compute $f_u=B\setminus B_u$ (lines 1–3).
2. For the first face set $H_c=\{\{a\}:a\in f_u\}$ (lines 4–5).
3. For each subsequent face start an empty candidate family `Gen`. Retain each $h_i$ intersecting $f_u$. For each disjoint $h_i$ add every $h_i\cup\{a\}$ for $a\in f_u$ (lines 6–14).
4. Deduplicate and discard every strict superset of another candidate after each face. Return surviving generators (lines 15–18). For no upper covers retain the algorithm’s empty family for scoring. The mathematical generator family at the top is $\{\varnothing\}$, which also gives $\beta=0$. Distinguish these conventions in tests.

**Algorithm 2 · CR (p. 9)**

1. Initialize both terms to zero. For nonempty $B$, count successful deletions and divide by $|B|$ (lines 1–10). Use Eq. (7) to guard the printed division.
2. Call Minigen and apply both conditions in Eq. (8) before dividing (lines 11–14).
3. Return the arithmetic mean and retain the component scores for audit (lines 15–16).

The paper reports $O(|B|+|U(c)|\,|H_c|)$ time and space. Measure intermediate candidate counts, derivation costs and minimality filtering separately during profiling. The stated bound alone does not budget for those operations.

## 4. Experimental protocol and targets

### Experiment I · Cross-partition agreement (§§4.1–4.2)

For each dataset and each measure, let $x_i$ be the reference score and $y_i$ the test score of the same intent. With $n=|S_r|=|S_t|$, $\bar x=n^{-1}\sum_i x_i$ and $\bar y=n^{-1}\sum_i y_i$, compute `pearson_xi` from `reference_scores` and `test_scores`.

$$
\xi=\frac{\sum_{i=1}^{n}x_i y_i-n\bar x\bar y}
{\sqrt{\sum_{i=1}^{n}x_i^2-n\bar x^2}\sqrt{\sum_{i=1}^{n}y_i^2-n\bar y^2}}. \tag{9}
$$

Use centered sums for numerical stability. Flag fewer than two pairs or zero variance as undefined. Retain repeated score pairs for distinct intents. Correlation measures linear association. A high value alone does not imply $y_i=x_i$.

Recreate Figure 2 with six rows in table order, blue CR squares on the left and red stability circles on the right. Label reference horizontally, test vertically and show computed $\xi$ in each title. Use a fitted straight line as a proposed rendering choice. The caption uses $\eta$ for the same statistic. Archive unrounded scores and correlations.

### Experiment II · Average time per concept (§4.2)

Repeat scoring on the same saved split. For each index, collect `reference_seconds` and `test_seconds` and calculate `tau_seconds`.

$$
\tau=\frac12\left[
\frac{\sum_{c_i\in S_r}t_i}{|S_r|}+
\frac{\sum_{c_j\in S_t}t_j}{|S_t|}
\right]. \tag{10}
$$

Proposed timing protocol: one separate timed pass per index and split with a monotonic high-resolution clock. Exclude loading, lattice construction, matching, logging and plotting. Include face construction, Minigen and all score-specific work. For recurrence-based stability, use fresh memoization within each side and time each shared concept request, including newly needed descendants. Report total scoring time, cache policy and traversal order. Do not time lookups into a table precomputed outside the timer. Report end-to-end time separately. Generate Figure 3 as a 2 × 3 grid of paired blue and red bars in seconds, each with its own scale.

### Published benchmarks

Correlations are transcribed from Figure 2 (p. 13). Times are **approximate** bar readings from Figure 3 (p. 14), converted to milliseconds per concept. No raw timing table appears in the manuscript.

| Dataset | CR ξ | Stability ξ | CR ≈ ms | Stability ≈ ms |
|---|---:|---:|---:|---:|
| Dirichlet | 0.9996 | 0.9865 | 0.60 | 1.40 |
| Coin-Toss | 1.0 | 0.9994 | 1.20 | 2.50 |
| LinkedIn | 0.9967 | 0.8491 | 8.0 | 35.0 |
| Diagnosis | 0.9997 | 0.9831 | 1.0 | 2.0 |
| PediaLanguages | 0.9675 | 0.6254 | 0.50 | 1.80 |
| Dolphins | 1.0 | 0.8352 | 0.022 | 0.048 |

Produce Table 1 from measured dimensions and counts. Compare computed values against the above in a separate report, including deviations and the speed ratio $\tau_{\mathrm{stability}}/\tau_{\mathrm{CR}}$. Do not tune data, filter pairs or substitute reference scores to force agreement.

## 5. Ambiguities and verification decisions

### Movies as a hand-checkable test (Fig. 1, pp. 4–9)

Column order is Action, Adventure, Drama, Animation, Criminal, Romantic, Comedy. The following row masks are a transcription of the incidence table. A one indicates an X.

| Movie | Mask | Movie | Mask |
|---|---|---|---|
| 1 | 1000000 | 7 | 0101100 |
| 2 | 1110100 | 8 | 0100100 |
| 3 | 1010000 | 9 | 0000100 |
| 4 | 1010000 | 10 | 0101110 |
| 5 | 0110100 | 11 | 1100101 |
| 6 | 0111100 | | |

For $A=\{2,5,6\}$ and $B=\{\mathrm{Adventure},\mathrm{Criminal},\mathrm{Drama}\}$, write $v,k,d$ for the three attributes respectively.

- The upper faces are $\{d\}$ and $\{v,k\}$. Thus $H_c=\{\{v,d\},\{k,d\}\}$ and only Drama is indispensable. Equations (6)–(8) give $\alpha=1/3$, $\beta=2/(8-2)=1/3$ and **CR = 1/3**, consistent with p. 9.
- Equation (3) admits $\{5\},\{2,5\},\{2,6\},\{5,6\},\{2,5,6\}$. The empty set derives all seven attributes, Movie 2 adds Action and Movie 6 adds Animation. Thus **intentional stability = 5/8**, whereas p. 6 reports 6/8.
- Equation (4) admits $\{v,d\},\{k,d\},B$, giving **extensional stability = 3/8**. This agrees with the printed decimal 0.375. The displayed numerator 2 is inconsistent.
- The face against intent $\{v,k\}$ is Drama, despite the Action example on p. 5. Against lower extent $\{2\}$ the extensional face is $\{5,6\}$, despite the printed $\{11\}$. Follow the set differences.

### Reconstruction choices

| Missing detail | Proposed treatment |
|---|---|
| Original context files, scaling and preprocessing | Prioritize archived matrices. Flag unmatched shapes and lattice sizes. Require documented scaling for Diagnosis and LinkedIn. For raw Dolphins edges assume symmetric binary adjacency with zero diagonal and keep all 62 columns after splitting. |
| Dirichlet concentrations, coin-toss parameters, generator versions and seeds | Prefer original generated files. Label newly generated data as surrogate. Use independent seeded binary fixtures for smoke tests only. |
| Split ratio, row order, seed and repetitions | Use the single 50/50 fallback above unless original partitions are recovered. A matching shared count alone cannot identify a split. |
| Stability orientation and algorithm | Use Eq. (3) as §4.1 specifies. Discussion on p. 14 mentions intent subsets, which correspond to Eq. (4). Report the dual separately, never choose the version by whichever correlation fits best. |
| Inclusion of top and bottom concepts | Include all shared intents under §4.1. Record extremal flags. An empty extent has Eq. (3) score 1 when its intent is all attributes. Check this explicitly if scatter ranges differ. |
| Timing boundaries and implementation | Use the specified measurement protocol. Treat hardware and algorithm differences as limitations on historical runtime comparisons. |

## 6. Implementation and verification

| File | Responsibility |
|---|---|
| `requirements.txt`, `config.yaml` | Tested pins, inputs, split settings, seeds, index selection, timing and output settings |
| `src/dataset.py` | Load, validate, generate fixtures, split and persist row IDs |
| `src/model.py` | FCA operations, lattice covers, Minigen, arithmetic CR and both exact stability modes |
| `src/train.py` | Run experiments, log progress and resume by dataset, split, method and input hash |
| `src/evaluate.py` | Match intents, compute Eqs. (9)–(10), export paired records, Table 1, Figures 2–3 and discrepancies |
| `test_pipeline.py`, `README.md` | Executable checks, installation, smoke test, data provenance and reproduction commands |

The tests check the Movies fixture, brute-force generators and both stability counts on small contexts, empty and singleton intents, split disjointness, consistent matches, undefined correlations and deterministic reruns excluding timing. Verify all six full input shapes with bounded synthetic fixtures, then exercise scoring and plotting end to end on tractable contexts. Keep synthetic success distinct from empirical replication.

