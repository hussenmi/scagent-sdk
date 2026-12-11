# Rule definitions

Each line: ID | pass | name | description. Query one rule with `grep '^F12 ' rules.md`, one pass with `grep '| draft |' rules.md`.

## Structure
S02 | structure | Noun-phrase headings | Headings are short noun or gerund phrases naming the procedure or analysis ("Peak calling", "Batch correction of the combined dataset"), not full sentences, questions or findings.
S16 | structure | Markdown heading levels | Headings are Markdown: `#` for Methods, `##` for sections, `###` for subsections within a section.
S03 | structure | One task per subsection | A subsection answers one question a reader would look up (how were the clusters obtained?), not one command. Steps that only exist to feed the next step are sentences in the same subsection.
S15 | edit | Merge short subsections | A subsection with fewer than three sentences joins its neighbour.
S04 | structure | Wet lab and computation in separate blocks | Bench work and computational analysis are seperated rather than combined.
S05 | structure | Data generation before analysis | First describe samples, experiments and data generation then the computational analysis block. Only exception: Methods papers.
S07 | structure | Pipeline order | Computational subsections follow data-flow order: QC, normalization, dimensionality reduction or batch correction, clustering, downstream analyses.
S08 | structure | Mirror results order | Downstream-analysis subsections follow the order of the main-text results; proxy: figure numbers cited in methods ascend from subsection to subsection.
S09 | draft | Overview before detail | A new method or a complex multi-step analysis opens with an overview paragraph (goal, key idea, or list of steps) before any detail.
S10 | facts | Inputs and outputs stated | For a method or pipeline, inputs and outputs are stated explicitly ("The inputs to X are...", "As output, X produces...").
S12 | draft | General then specific | A method is first described generically (dataset-independent); then the concrete settings.
S14 | facts | Data and code availability | Methods cite the data accession and code repository; a separate Code Availability statement gives the repository, archived DOI and licence.

## Flow and rationale
F12 | draft | Goal-first openings | Each step or analysis opens with its purpose or question ("To quantify X, we ...", "To determine whether ..."), not with the tool or data.
F02 | draft | Problem before solution | State the limitation or data property that motivates first ("Because scATAC-seq is sparse ...", "Gaussian kernels assume uniform density; however ...; thus we ...").
F03 | draft | Choices justified | Parameter, tool or design choices come with a reason (because, since, to avoid, as recommended, "we favoured X due to ...").
F04 | draft | Alternatives acknowledged | The standard or alternative approach is named, with the reason it was not used or how the chosen approach differs.
F05 | draft | Plain-language after formalism | An equation, metric or technical step is followed by an interpretation ("In other words ...", "Intuitively ...", "High entropy indicates ...").
F06 | draft | Concrete examples | Abstract criteria are illustrated by a specific example ("for example, PTPRC for immune cells").
F07 | draft | Sequence | Explicit sequence words link steps (First, Next, Then, Finally, Subsequently, "we then").
F13 | draft | Steps report their output | A processing step ends with what it produced, with counts where possible ("yielded 155,098 cells", "12 clusters"), or where the output goes next.
F14 | edit | Omissions stated once | A standard step that was not run (cell filtering, doublet detection, batch correction or similar) is stated once, where a reader expects it, with the reason if a source gives one. Sentences do not repeat that nothing was removed.
F09 | draft | Robustness and sanity checks | Methods describe checks that a choice does not drive the results (robustness to parameter ranges, full versus downsampled comparison, validation on independent data).
F10 | draft | Observation-then-decision statements | Methods contain brief observations that justify a decision ("We observed X; therefore we ...", "As expected ...").
F11 | draft | Caveats and usage guidance | Methods state when the approach may fail or give recommendations to users ("We recommend ...", "This number should be adapted ...").
N04 | draft | Flow from previous step | A step that builds on an earlier one opens with a clause restating what the earlier step produced ("Given the metacells identified above, ...", "Using the batch-corrected matrix, ...").

## Language
L01 | edit | Active "we" for analysis | Use active first-person plural.
L03 | edit | Past tense for actions performed | Completed procedures and analyses of this study are in past tense ("Cells were sorted ...", "We clustered ...").
L04 | edit | Present tense for definitions | Algorithm definitions, model properties and what a tool does are in present tense ("ArchR first clusters ...", "The kernel encodes ...").
L05 | edit | Abbreviations defined at first use | Abbreviations are expanded at first use within the methods.
L06 | draft | Tool explained in one clause | When an external tool is first used, a short clause says what it does ("chromVAR ... provides a per-cell deviation score ...", "SEQC performs read alignment ...").
L07 | edit | Cite and abbreviate established protocols | Published procedures are cited, not re-described ("as previously described (ref)", "following the manufacturer's instructions"); only additions and deviations are spelled out.
L09 | edit | Quantified, not vague | Operative criteria are numeric with units; vague quantifiers ("several", "some", "high") are not used for them.
L10 | edit | Quantities, not storage | Text names the quantity. Do not mention, where it's store. Do not mention object keys, file names, hashes or local paths. Say "the UMAP embedding", instead of `X_umap` 
L11 | edit | Long lists in tables | Methods are paragraphs, not bullet lists or tables. A per-item list longer than four items (markers per cell type, cells per cluster) becomes two to four examples plus a table reference (`[TODO: Supplementary Table]`).
E43 | edit | Human gene nomenclature | Human gene symbols are italic capitals (*TP53*); proteins are roman (TP53).
E44 | edit | Mouse gene nomenclature | Mouse gene symbols are italic with an initial capital only (*Trp53*); proteins are roman capitals (TRP53).

## Mathematics and notation
M01 | draft | Symbols defined at first use | Every symbol is defined in the sentence that introduces it or in a "where ..." clause right after the equation.
M02 | draft | Dimensions and index sets described | Matrices, vectors and indices come with dimensions or ranges (M in R^{n x n}; i = 1...n; "n is the number of cells").
M03 | draft | Equations embedded in sentences | Displayed equations are introduced ("is given by", "we define", "as follows:") and continued by "where ...".
M04 | draft | Objective or model before algorithm | The optimization problem is written down first; the optimization or inference procedure is described separately afterwards.
M08 | facts | Constraints, initialization, convergence | Iterative algorithms specify constraints, initialization and stopping or convergence criteria.
M10 | draft | Equations numbered | Displayed equations are numbered and referred to by number.
M13 | draft | Symbols appear with noun | Quantities are named in words alongside their symbol ("the kernel matrix M", "cell i"); no sentence starts with a symbol, and words separate adjacent formulas.
E33 | edit | Notation typesetting | Variables are italic, vectors bold and unit symbols roman; equations are editable text, not images.

## Reproducibility of computation
P01 | facts | Software versions | Tools are named with version numbers.
P02 | facts | Citation at first mention | Every referenced tool, method or dataset is cited at first mention. If no source gives the reference, write `[TODO: citation]` after the name; authors and years are not written from memory.
P03 | facts | Parameters inline | Non-default parameter values are given explicitly, usually in parentheses (k = 30, t = 3); use of defaults is stated.
P16 | facts | State reason for key choices | The number of PCs, the clustering resolution or k, and each removal threshold come with how they were chosen (variance explained, stability across k, distribution of the metric). If no source says, write `[TODO: how X was chosen]`.
P14 | facts | Explicit thresholds and criteria | Filters give a numeric cut-off and the quantity it acts on ("> 20% mitochondrial molecules"); categorical calls give an explicit criterion ("a cell was called X if ...").
P06 | facts | Input of each step named | Each analysis states which representation it used (raw counts, log-normalized, top 50 PCs, batch-corrected matrix).
P08 | facts | Versions | Genome builds, annotation releases and database versions are specified (hg38, GRCm38, MSigDB v7.1).
P11 | facts | Model training and seeds | Models state architecture, optimizer, learning rate, epochs, batch size, hardware and replicate runs; every stochastic step (training, subsampling, UMAP, clustering) reports its random seed.
P13 | facts | Dataset provenance | Every dataset, new or public, has a source, accession or reference, and a size or brief description.
N09 | facts | Unit of analysis named | Each analysis names the set it ran on (per sample, pooled, which cell subset) with its n, in the sentence introducing it.
N12 | facts | Annotation evidence named | Cell-type annotation and cluster-removal sentences name the specific marker genes or evidence used.
P15 | facts | Figure description | A figure's method describes everything that conveys information and is thus variable: the plot type or embedding, which cells or samples are shown or hidden, and what colour or marker size encodes. Don't describe rendering details, such as fonts, resolution, legend position, file format, and marker size unless it encodes a value

## Statistics
T01 | facts | Test named per comparison | Each comparison names its test (sidedness, pairing) and reports the exact P value, test statistic, degrees of freedom, effect size and confidence interval.
T03 | facts | Replicates and n defined | n, biological versus technical replicates, and summary statistics (mean +/- s.d. or SEM) are defined in the methods.
T04 | facts | Null models described | Empirical p-values state the null: the permutation or background scheme and the number of permutations.

## Wet lab
W01 | facts | Reagent identifiers | Each reagent gives vendor, catalog number and RRID where available (clone and dilution for antibodies); drugs give generic name, dose and route.
W02 | facts | Quantities with units | Each step gives volumes, concentrations, times, temperatures and centrifugation force as applicable.
W03 | facts | Instruments and kits identified | Instruments, kits and acquisition software are named with manufacturer and model or version.
W04 | facts | Biological material specified | Species or strain, sex, age and source are given; cell lines have authentication and mycoplasma testing.
W05 | facts | Sequencing specifics | Chemistry or kit version, platform, and read configuration, depth or target cell numbers are given.
W06 | structure | Chronological protocol order | Steps are narrated in the order performed (collection, processing, staining or sorting, library preparation, sequencing).
N15 | facts | Performer attributed | Steps done by a core facility, vendor or specialist (pathologist, sequencing core) are attributed in the sentence describing them.

## Cross-referencing
X01 | verify | Figure callouts | Each analysis cites the figure or table panel it produces; use a placeholder if unknown.
X03 | verify | Numbers checked against sources | Every number matches its source, and parts add up to their totals (cells shown = all cells minus cells hidden; clusters per label sum to the cluster count).
X04 | verify | Source conflicts flagged | When two sources disagree (a prose summary says 50 PCs, the recorded call says 30), the recorded parameters win and the conflict is marked `[TODO: ...]`.
X02 | edit | Internal cross-references | Earlier procedures are referenced by subsection name or "as described above" rather than repeated.
N07 | edit | Similar repeated procedures | A procedure repeated on another dataset or condition is described by reference plus only the differences ("as above, except ...", "with the following modifications").
