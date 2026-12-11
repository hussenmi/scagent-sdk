# Rule examples

Each line: rule ID | publication ID | example. Examples from the v0 corpus (v0/writing_skill/rules.md); query with `grep '^F12 ' examples.md`.

S02 | 2021_Guttikonda | 'Derivation of microglia from hPSCs', 'Diffusion map embedding', 'Calculation of gene trends over pseudotime', 'Primers'.
S02 | 2021_Bachireddy | 'Preprocessing single-cell RNA-seq data', 'Removing doublets.', 'Common Factor Analysis', 'Guide for choice of parameters.'
S02 | 2023_Persad | Headings are noun phrases: "Peak calling", "Construction of the affinity kernel matrix", "Gene accessibility scores".
S03 | 2025_Moorman | 'Feature selection.', 'Co-embedding.' and 'Classification.' each cover one step of the classifier, 1-2 paragraphs each
S03 | 2022_Barriga | Leaf subsections hold one procedure each, e.g. 'HDR knock-in of MACHETE cassette', 'Milo analysis on CD8+ T cells'
S03 | 2019_Fisher | Each heading covers one procedure in 1-3 paragraphs, e.g. 'Colony formation assay', 'Transduction of T cells'
S04 | 2019_Wei_PMC6842624 | Mice, cell lines, human subjects, antibodies and acquisition precede the analysis, dataset and statistics sections
S04 | 2024_Deep | Bench sections ("Mice" to "scTCR-seq") form one block, followed by one block "scRNA-seq computational analysis".
S04 | 2026_JimnezSnchez | 'Biospecimen collection' and 'Experimental methods' then 'Algorithmic development' and 'Computational analysis'
S05 | 2025_Fu | EXPERIMENTAL MODEL AND STUDY PARTICIPANT DETAILS and METHOD DETAILS both precede QUANTIFICATION AND STATISTICAL ANALYSIS
S05 | 2019_Nowotschin | Embryo collection, library preparation and sequencing precede 'Bulk RNA-seq processing', 'Palantir' and the lineage analyses
S05 | 2021_Chan | 'EXPERIMENTAL MODEL AND SUBJECT DETAILS' and 'METHOD DETAILS' both precede 'QUANTIFICATION AND STATISTICAL ANALYSIS'
S07 | 2019_Brown | SEQC alignment and filtering, then normalization, then PCA, then Phenograph clustering, then annotation, then trajectories
S07 | 2019_Wei_PMC6664799 | Bead normalization and debarcoding, then gating, then clustering and t-SNE, then archetypes, then densities and paths
S07 | 2020_Goswami | Bead normalization, demultiplexing, gating, arcsinh transformation, subsampling, t-SNE, clustering, meta-clustering
S08 | 2025_Haviv | Application subsections cite Fig. 2 (seqFISH), then Fig. 3, Fig. 4, Fig. 5 (MERFISH) and Fig. 6 (Xenium) in ascending order
S08 | 2024_Deep | Dataset subsections cite figures in ascending order: "(Figs. 1, 2, S1, and S2)", "(Fig. 3)", "(Fig. 4)", "(Fig. 5 a)", "(Fig. 6)".
S08 | 2019_Fisher | Supplementary figure callouts ascend across subsections: fig. S13, fig. S14, fig. S15A, fig. S15B
S09 | 2022_Barriga | The premise behind MACHETE is to give cells that bear the deletion of interest a selective advantage over unedited cells
S09 | 2022_Chu | Here we provide a summary of BayesPrism and its use in this manuscript. BayesPrism is comprised of two functional modules
S09 | 2025_Haviv | Our spatial covariance framework includes three components: the COVET statistic, a similarity metric and an algorithm
S10 | 2022_Chu | The following notation will be used upon describing the raw input: Shared between bulk and scRNA-seq: G, number of genes
S10 | 2023_Burdziak_PMC10311321 | The required input is a scRNA-seq count matrix in AnnData format and bulk ATAC-seq, scATAC-seq, or multiome-derived peaks
S10 | 2026_Cowley | “Inputs included de novo peak-by-cell accessibility matrices (PeakMatrix)”; “The model is trained to predict two outputs”.
S12 | 2022_Barriga | Generic cassette description then 'For the 4C4 locus, we designed two independent sets of guides for each deletion'
S12 | 2026_Reyes | Throughout this work, we make use of diffusion maps as a latent representation of single-cell expression data
S12 | 2023_Burdziak_PMC10311321 | Dataset-independent description here; application deferred: 'it outputs a cell-specific TF activity score... (detailed below in Section 4.4)'
S14 | 2020_Price | 'The complete RNA sequencing dataset is available at accession GSE132737 in the NCBI Gene Expression Omnibus repository'
S14 | 2025_Remsik | “Raw and preprocessed data were deposited to the NCBI GEO under accession number GSE221522.”; no code repository.
S14 | 2019_Wei_PMC6842624 | 'Mass cytometry data have been deposited in the Flow Repository (murine TIL data; repository ID: FR-FCM-ZYQQ)'
F12 | 2025_Brooks | "To identify temporal gene expression trends in the neural plate, we first separated our complete neural plate dataset"
F12 | 2026_JimnezSnchez | To mitigate noise and sparsity, we restrict single-cell copy-number inference to regions that are known... to harbor CNAs
F12 | 2023_Persad | "To systematically assess the sensitivity of SEACells to capture rare cell states, we performed a downsampling experiment"
F12 | 2019_Wei_PMC6664799 | 'To understand the order of molecular events leading to such expanded population(s), we constructed paths along the data manifold'
F12 | 2025_Moorman | Most analysis subsections open with the goal: 'To determine ISC-specific marker genes, we performed ...', 'To assess whether the cell type promiscuity ... we used MAST'
F02 | 2023_Burdziak_PMC10311321 | However, coexpression may be confounded by multiple factors which produce high coexpression amongst noninteracting genes
F02 | 2021_Bachireddy | "Since there were significant differences in the size of samples and meta-clusters, we aimed to account for the uncertainty"
F02 | 2025_Haviv | The Frechet distance has time complexity of O(k3) and is, thus, computationally intractable for large-scale datasets
F03 | 2019_Wei_PMC6664799 | 'We utilized this adaptive kernel to mitigate any potential effects of differences in cell density along the manifold'
F03 | 2023_Persad | "Because the first mode represents NFRs, we altered the ArchR pipeline to identify peaks using only the NFR fragments"
F03 | 2026_JimnezSnchez | We chose 30 neighbors to balance between adding noise (<20 neighbors) and losing biological variation (>50 neighbors)
F04 | 2026_Cowley | “instead of training separate ChromBPNet models for each time point, which would reduce comparability across datasets”
F04 | 2019_Nowotschin | 'rather than treating lineage decisions as bifurcations, cell fate choices are modeled as continuous probabilistic processes'
F04 | 2025_Moorman | While non-negative matrix factorization has been used to identify cancer gene programs21,22, it is a linear method
F05 | 2026_JimnezSnchez | An NMI score of 1 indicates perfect agreement between clusterings, whereas 0 indicates completely independent clusterings
F05 | 2020_Goswami | 'In physical terms, the EMD quantifies the minimum "cost" of converting one pile of some material (e.g. dirt) into another'
F05 | 2024_Deep | "The neighborhood weight vector captures regions of phenotypic similarity to a given clonotype on the data manifold."
F06 | 2025_Brooks | "for example mitochondrial gene-enriched stressed cells"; "(e.g. GM42418, which was the most significantly upregulated)"
F06 | 2024_Gan | "(e.g., MGL1, MGL2, and MGL3 clusters in the atlas corresponding to different states of the same taxonomy of microglia, MG)"
F06 | 2023_Burdziak_PMC10311321 | e.g. if TF j activates target i, then we expect to see high levels of i whenever levels of its activator j are high
F07 | 2020_Price | 'layering 0.75% agar in media, 0.75% agar and 2x104 cells, 0.75% agar in media, and complete media ... in the listed order'
F07 | 2024_Gan | "Lastly, we applied the Milo function graphSpatialFDR"; "As the first step, neighborhoods that were connected in kNN graph"
F07 | 2025_Remsik | “We next removed any genes that had counts equal to 0 after filtering.”; “Then, 2 weeks later, mice were challenged”.
F13 | 2020_Goswami | 'merged into one large count matrix, of size 13,263 cells (ranging from 2,763 to 3666 cells per patient) by 19,187 genes'
F13 | 2022_Niec | "After Scrublet, 2239, 5193, 896, and 430 cells were retained for downstream analyses"; "which generated 11 clusters in total".
F13 | 2026_JimnezSnchez | Removing four such noisy clones left a total of 62 clones (95-1,613 cells per clone, median = 618 cells) containing 40,994 cells
F13 | 2025_Fu | We used the resulting normalized count matrix of high-quality cells for additional down-stream analysis described below.
F13 | 2019_Nowotschin | 'The genes comprising these clusters were identified by cutting the hierarchical clustering tree to yield three clusters'
F13 | 2022_Niec | "This step generated 95 neighborhoods."; "θf was used for all downstream analysis."; "which generated 11 clusters in total".
F09 | 2024_Weiler | "To verify that thresholding the transition matrix does not alter biological findings, we compared fate probabilities"
F09 | 2019_Wei_PMC6664799 | 'We confirmed that archetype identification is highly robust and identifies similar archetypes upon independent runs'
F09 | 2026_Reyes | Dedicated subsection '#### Robustness of results to niche size' repeats the analysis varying radius 15-200 μm in 5-μm steps
F10 | 2024_Weiler | "As the RNA-velocity-based analysis did not identify the cDC cluster as a macrostate" ... "we computed three macrostates"
F10 | 2021_Bachireddy | "a chi-square test rejected the hypothesis of model fit (p<0.05). Hence, we increased the number of factors to three"
F10 | 2024_Gan | "This choice was based on the observation that Actb and Gapdh exhibited heightened expression in metastasis-associated DAM"
F11 | 2025_Nazaret | “Other distributions can replace the choice of negative binomial distribution if the user believes it is more appropriate”
F11 | 2024_Weiler | "we caution against the analysis thereof"; "Instead, we encourage visualizing cellular dynamics through random walks"
F11 | 2021_Bachireddy | "we recommend setting these parameters with small values and checking the empirical fit of the posterior to both data types"
N04 | 2026_Reyes | Starting from QC-filtered count matrices (see Data preprocessing and quality control), we merged data from two conditions
N04 | 2020_Goswami | 'for downstream analysis (clustering, etc.) PCA pre-processing as described above was applied to this imputed count matrix'
N04 | 2019_Nowotschin | 'Diffusion components were computed by using the Harmony augmented affinity matrix and used as inputs for Palantir'
L01 | 2026_JimnezSnchez | We developed IntegrateCNV to infer per-cell copy-number variation from single-cell or snRNA-seq paired with... bulk WES data
L01 | 2022_Lange | "We compute a KNN graph to constrain the set of possible transitions to those consistent with the global topology"
L01 | 2024_Weiler | "We computed the transition matrix with the soft thresholding scheme"; "we filtered out genes expressed in fewer than ten cells"
L03 | 2025_Brooks | "Cells were clustered with PhenoGraph with the number of nearest neighbors set to 30"; two present-tense slips (we use).
L03 | 2026_Cowley | “Peaks were called for each replicate with MACS3”; rare present-tense slips in the scRNA-seq QC and PersistNet training text.
L03 | 2025_Remsik | “Cancer cells were injected into mice between 6 and 16 weeks of age.”; the recurring 'we run' is the only slip.
L04 | 2019_Wei_PMC6664799 | 'Diffusion distance is a graph-based approach to robustly measure distances between points in a high-dimensional space'
L04 | 2023_Persad | "ArchR first clusters single-cell data and uses the MACS2 peak caller64 to identify peaks separately for each cluster."
L04 | 2024_Weiler | "Kernels estimate transition matrices"; "the PseudotimeKernel downweighs graph edges pointing into the reference cell"
L05 | - | (no corpus examples)
L06 | 2022_Barriga | SEQC then corrects for unique molecular identifiers and cell barcodes and filters cells with high mitochondrial fraction
L06 | 2025_Fu | MAGIC84, a graph-diffusion based imputation algorithm that removes sparsity and noise in single-cell gene expression data
L06 | 2026_JimnezSnchez | Scrublet... simulates doublets from the observed data and uses a kNN classifier to calculate a continuous doublet_score
L07 | 2023_Burdziak_PMC10311321 | As in previous approaches (Bachireddy et al. 2021), candidate TF regulators can be derived directly from epigenetic data
L07 | 2021_AlonsoCurbelo | "ATAC-seq libraries were prepared using the NEBNext High-Fidelity 2x PCR Master Mix (NEB M0541) as previously described37"
L07 | 2025_Brooks | "following standard 10X Genomics protocols"; "In brief, cells were washed once with PBS containing 1% bovine serum albumin"
L09 | 2024_Weiler | "cells for which more than 15% of counts originate from mitochondrial genes and cells expressing more than 3,500 genes"
L09 | 2019_Nowotschin | 'incubated in Pancreatin/Trypsin (2.5% Pancreatin / 0.5% Trypsin in PBS) for 5 min'; 'targeting a 2,500-10,000 cell range'
L09 | 2020_Goswami | 'Samples with less than 600 events in the final gate ... were excluded'; 'q<0.05 was considered statistically significant'
E43 | - | (no corpus examples)
E44 | - | (no corpus examples)
M01 | 2026_JimnezSnchez | where pi is the proportion of cells within the clone assigned to archetype i and k=18 is the number of unique archetypes
M01 | 2019_Wei_PMC6664799 | 'where X is-in Rd*n is the data matrix, C is-in Rn*p is the coefficient matrix and Z is-in Rd*p is the matrix of archetypes'
M01 | 2024_Gan | "where the mask value at position (x,y) was set to 1 if it belonged to a cancer cell"; "which we denoted as"
M02 | 2023_Burdziak_PMC10311321 | a vector with dimension equal to the number of regulators (determined by the epigenetic mask) for target gene i
M02 | 2025_Nazaret | “The set of all genes is G, and the set of conditions is C.”; cells and genes indexed 1..N and 1..G, k = 1..K.
M02 | 2021_Chan | we consider the bulk expression matrix of dimension S x G, where S is the set of SCLC-A and SCLC-N cell lines
M03 | 2021_AlonsoCurbelo | "The combined ATAC-RNA scores for each TF and comparison was calculated by multiplying these weighted RNA- and ATAC- scores:"
M03 | 2025_Haviv | we swap the matrix square root (MSQR) and product operation in the last term ... and define the AOT distance as:
M03 | 2019_Brown | 'calculated as the L1 norm of the cumulative distribution functions under comparison, EMD = ||CDF1 - CDF2||1'
M04 | 2024_Kunes | "Full Spectra model" and "Pseudolikelihood function" come before "Optimization", "EM", "Adam" and "Initialization".
M04 | 2025_Nazaret | Subsection 'The generative model' precedes 'Decipher’s inference'; in basis decomposition 'The model' precedes 'The inference'.
M04 | 2026_JimnezSnchez | 'we can consider each profile as a draw from a multivariate categorical mixture model' precedes the E-step/M-step update equations
M08 | 2022_Chu | chain.length = 1,000, burn.in = 500 and thinning = 2; maximum number of iterations of the conjugate gradient method was set to 10^5
M08 | 2021_Chan | tolerance for stopping condition 10-4, maximum number of iterations 500, and number of factors k = 30
M08 | 2026_JimnezSnchez | we perform five random restarts and select the model that has the highest likelihood; splitting terminates 'if the BIC score does not improve'
M10 | 2022_Chu | Equations numbered 1-20 and recalled by number: 'we adjust [psi] by adding a pseudo-count similar to equation (2)'
M13 | 2019_Wei_PMC6664799 | 'where ||i - j|| is the distance between cells i and j and sigma is the standard deviation of the Gaussian kernel'
M13 | 2022_Lange | "We aggregate these probabilities in the transition matrix P"; "Row i in χ softly assigns cell i to the set of ns macrostates."
M13 | 2024_Weiler | "The CytoTRACE score c is then given by scaling"; "Consider a transition matrix T, cell j with neighborhood N(j)"
E33 | - | (no corpus examples)
P01 | 2026_JimnezSnchez | the SEQC (version 0.2.4) pipeline; cutadapt (version 1.9.1); Scanpy (version 1.9.8); GATK (version 3.4-0)
P01 | 2025_Moorman | PhenoGraph (v.1.5.7), Scanpy (v.1.9.1), MAST (v.1.16.0), Hotspot (v.0.9.1), ImageJ (v.1.53t)
P01 | 2024_Gan | "Scanpy software121 (version 1.6.0) in Python (version 3.8.5)"; "MAST129 (version 1.16.0)"
P02 | 2019_Wei_PMC6664799 | 't-SNE dimensionality reduction (van der Maaten and Hinton, 2008) and PhenoGraph clustering (Levine et al., 2015)'
P02 | 2022_Lange | Superscript reference at first mention: "computed with scVelo15", "we use MAGIC67 by default", "We used BBKNN103".
P02 | 2024_Weiler | "relying on the standard single-cell biology tools Scanpy84 and AnnData85"; "as implemented in scVelo8 or MAGIC76"
P03 | 2024_Weiler | "Unless stated otherwise, all functions were run with default parameters."; "(scanpy.pp.filter_genes with min_cells=10)"
P03 | 2024_Gan | "expected-cells = 10000, total-droplets-included = 50000, fpr = 0.01 (default value), and epochs = 150 (default value)"
P03 | 2020_Laughney | "(parameter k = 30, Extended Data Fig. 3a)"; "We used default parameters (Gaussian kernel) and specified 10 contour levels."
P14 | 2025_Brooks | "genes expressed in fewer than 10 cells were excluded from feature selection"; "(3) Percent mitochondrial RNA <20%."
P14 | 2019_Wei_PMC6664799 | 'we filtered out proteins whose averaged expression over all the iterations did not exceed an arcsinh transformed value of 0.5'
P14 | 2022_Niec | "cells with a mitochondrial fraction above 15%"; "Spots with less than 2000 UMIs in the small intestine dataset".
P14 | 2025_Haviv | We labeled clusters for which the (z-scored) ratio between the highest and second-highest expressed gene set is above 1.5
P14 | 2021_Chan | we consider cell clusters to be cancer if they are enriched in reads calling SNVs compared to immune and mesenchymal cells
P14 | 2019_Setty | 'Genes with FDR corrected p-value < 1e-2 and absolute log fold change > 1.25 were considered significantly different'
P06 | 2024_Romero | "with variance-stabilized log2 fold changes calculated by DESeq2 as ranking metric"; "(using un-deconvolved raw counts)"
P06 | 2024_Gan | "We isolated the log-transformed, normalized UMI counts of the cells of interest"; "on the (raw) SEQC output count matrices"
P06 | 2022_Chu | we then applied DESeq2 variance-stabilizing transformation46 over the inferred macrophage gene expression profiles
P08 | 2020_Wang | 'Alignment was performed to the hg38 annotation'; 'A glioblastoma multiforme (TCGA, Provisional) dataset from cBioPortal'
P08 | 2024_Romero | "to align reads to the mm10/GRCm38 reference genome"; "was mapped to human reference genome GRCh38"; "msigdbr v.7.5.1"
P08 | 2026_JimnezSnchez | mapped to the b37 reference genome from the Broad GATK resource bundle; Single Nucleotide Polymorphism Database (version 138)
P11 | 2025_Haviv | the encoder and two decoder networks consist of three hidden layers, each with 1,024 neurons; ADAM optimizer with learning rate 10-3
P11 | 2024_Kunes | "We run 10 independent trials for 7 different levels of correlation"; "repeating this process five times". No seeds.
P11 | 2026_JimnezSnchez | we perform five random restarts; 'repeated the analysis 20 times with a different random seed'; 'performed 1,000 permutations'
P11 | 2020_Laughney | "sampling 500 cells, repeated 50 times to achieve the range of values reported"; "We repeat this procedure 100 times". No seeds.
P13 | 2019_Nowotschin | 'The bulk RNA-seq expression datasets generated are listed in Supp. Table. 13. All samples were generated in duplicate'
P13 | 2021_AlonsoCurbelo | "2 independent public datasets of microarray data from human PDAC and normal pancreas samples (GSE7172923 and GSE6245273)"
P13 | 2021_Chan | a bulk microarray dataset of 54 SCLC-A and SCLC-N cell lines from the Cancer Cell Line Encyclopedia (Barretina et al., 2012)
N09 | 2022_Chu | We first selected tumor samples with inferred macrophage fractions (by BayesPrism) >5%: 127 GBM, 26 HNSCC and 225 SKCM samples
N09 | 2026_JimnezSnchez | archetype analysis per site, which includes only cancer cells from the same organ (470-23,950 cancer cells per organ, median 4,031)
N09 | 2020_Goswami | 'of size 794 clusters (across 45 samples) by 34 markers for the CD45+ TIL analysis, and 486 clusters (across 30 samples) by 32 markers'
N12 | 2021_Chan | for example, PTPRC for immune cells, EPCAM for epithelial cells, COL1A1 for fibroblasts, and CLDN5 for endothelial cells
N12 | 2020_Goswami | 'did not express any canonical immune typing markers at an appreciable frequency (CD45, CD3, CD8, CD4, CD14, CD68, etc.)'
N12 | 2026_Cowley | “UB cells were identified by high expression of Krt14 and Krt5”; removals name “high PTPRC gene scores” and Krt6a.
T01 | 2024_Kunes | "a Wilcoxon matched-pairs signed-rank test for paired samples"; "If not indicated differently, all P values are two-sided"
T01 | 2024_Romero | "The statistical significance was computed using a two-sided Wilcoxon test."; "We performed one-sided paired Student"
T01 | 2021_Chan | Quantitative analyses of in vitro and in vivo experiments include two-tailed Student's t test with unequal variance
T03 | 2025_Brooks | "Cranial tissues from three to five embryos were pooled per replicate; four to six replicates were analyzed per stage"
T03 | 2026_Cowley | “with four wounds per mouse being used as technical replicates”; “with 2 or 3 mice pooled per biological replicate”.
T03 | 2021_AlonsoCurbelo | "of independent biological replicates (mice)"; "independent biological replicates (individual mouse) per condition"; s.e.m. stated.
T04 | 2021_Bachireddy | "We also performed permutation tests with creating 500 randomly selected genesets of the same size of each manually curated geneset"
T04 | 2024_Kunes | "We sample B of these matrices and take the average of the sorted eigenvalues"; "Typically B is set to 100."
T04 | 2026_Cowley | “Five thousand random permutations of 934 unchanged domains were used to derive a background distribution”
W01 | 2019_Setty | 'purchased from AllCells, LLC. (Cat. No. ABM022F)'; 'Chromium Single Cell 3` Library and Gel Bead Kit V2 (Cat. No. 120234)'
W01 | 2024_Romero | "10-cm collagen-coated plates (Corning, 356450)"; "(Tocris, 1254)"; antibodies delegated to Supplementary Table 10.
W01 | 2023_Glasner | "liberase (Sigma-Aldrich, 05401020001)"; "VEGF-A antibody (R&D clone AF-493-M)"; staining antibodies via Supplementary Table 20.
W02 | 2025_Nazaret | “Cryopreserved mononuclear cells were thawed into 10 ml of prewarmed FACS buffer”; times, temperatures and 300 x G given.
W02 | 2019_Wei_PMC6842624 | 'incubated with 2% of each bovine, murine, rat, hamster, and rabbit serum in PBS with 25 ug/mL 2.4G2 antibody at 4 C for 10 min'
W02 | 2026_Cowley | “incubated with 2 μl 10% SDS and 2.5 μl 20 mg/ml proteinase K at 70°C for 2 hours”; no centrifugation forces.
W03 | 2021_Bachireddy | "run on a 5-laser FACSAria II (BD Biosciences) cell sorter"; "sequenced on the Illumina HiSeq X or NovaSeq S4 platform".
W03 | 2025_Nazaret | “Cell sorting was performed on a Sony SH800.”; “sequenced on an Illumina HiSeq 2500 (High Output) and NovaSeq platform”.
W03 | 2022_Niec | "an inverted LSM 780 laser scanning confocal microscope (Zeiss)"; "Applied Biosystems 7900HT Fast Real-Time PCR machine".
W04 | 2025_Moorman | Organoids were verified on the basis of short tandem repeats ... and were routinely tested for mycoplasma contamination
W04 | 2021_Chan | H82 (male)... purchased from ATCC, authenticated through the STR characterization method and regularly tested for Mycoplasma
W04 | 2026_JimnezSnchez | Warm autopsy samples were collected from a 35-year-old female patient with informed consent to the Last Wish Program
W05 | 2019_Setty | 'sequenced on Illumina HiSeq 2500 system (HiSeq SBS V4 chemistry kit)'; '8700 cells ... targeting recovery of 5000 cells'
W05 | 2022_Barriga | Final libraries were sequenced on the Illumina NovaSeq S4 platform (R1, 28 cycles; i7, 8 cycles; and R2, 90 cycles)
W05 | 2026_JimnezSnchez | Library sequencing was performed on Illumina NovaSeq 6000 instruments using a paired-end 2 x 150-bp configuration
W06 | 2025_Fu | Southern blot narrates digestion, gel, washes, blotting, crosslinking, hybridization and exposure in the order performed
W06 | 2021_Chan | Sample processing headings run dissociation -> pleural effusion collection -> staining for sorting -> single-cell RNA-seq
W06 | 2026_Cowley | “skin was minced then digested with 0.5 mg/ml Liberase TL”, then filtering, staining and intracellular staining in order.
N15 | 2020_Wang | 'Surgical specimens were collected from the surgical suite ... following diagnostic confirmation by a neuropathologist'
N15 | 2025_Moorman | Tissue processing and histopathological data interpretation were overseen by an expert gastrointestinal pathologist (J.S.)
N15 | 2025_Nazaret | “FAB information for samples was provided by BCLQ”; sequencing is attributed to the MSKCC Integrated Genomics Operation Core.
X01 | 2023_Burdziak_PMC10311321 | These can take on positive values (denoting target activation) or negative values (denoting target repression) (Fig. 1A)
X01 | 2023_Glasner | "This result is presented as a heat map in Fig. 2i for endothelial cells"; "(Fig. 5d and Supplementary Table 15)".
X01 | 2019_Wei_PMC6664799 | 'We obtain an average Rand index = 0.8597 and NMI = 0.8839 for the T cell clusters in the context of Ctla4 knockout (Fig. S1D)'
X02 | 2024_Gan | "(see Basic analysis of single-cell transcriptome in scRNA-seq data analysis)"; "as described above (see Animal studies)"
X02 | 2026_Cowley | “Immunofluorescence was performed as described above”; computational sections point to earlier sections by quoted heading name.
X02 | 2022_Chu | We then use the same generative process as described in equations (3)-(6) by replacing [phi'] with the sample-specific reference
N07 | 2026_JimnezSnchez | snRNA-seq data were collected following the same protocol described in the snRNA-seq data preprocessing... sections above
N07 | 2025_Haviv | with default parameters (see the 'Benchmarking imputation' subsection), except that we applied Tangram with 'cell-type' mode
N07 | 2022_Pitter | Cancer cells were isolated from autochthonous KPCT PDAC tumors by flow cytometry as above and frozen in Bambanker
