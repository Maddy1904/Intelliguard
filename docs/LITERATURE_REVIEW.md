# Verified literature review

The following publications were checked against official repository documentation,
publisher/index records, conference programs or author-hosted papers. Their results
are not copied into IntelliGuard's results table.

1. Shin, H.-K., Lee, W., Yun, J.-H., and Kim, H. (2020). **HAI 1.0:
   HIL-based Augmented ICS Security Dataset**, CSET 2020.
   [USENIX paper](https://files.usenix.org/s3fs-public/cdn/cset20-paper-shin.pdf).
   Establishes the hardware-in-the-loop industrial dataset context. This paper
   describes HAI 1.0, not every release; release-specific documentation governs
   this project's selected HAI 21.03 files.
2. Shin, H.-K., Lee, W., Yun, J.-H., and Min, B. G. (2021). **Two ICS Security
   Datasets and Anomaly Detection Contest on the HIL-based Augmented ICS Testbed**,
   CSET 2021. [Conference paper](https://cset21.isi.edu/papers/cset21-1.pdf).
   Describes the expanded testbed and HAI 21.03. It motivates examining operating
   scenarios and evaluating attack episodes rather than treating samples as IID.
3. Davari, N., Veloso, B., Ribeiro, R. P., Pereira, P. M., and Gama, J. (2021).
   **Predictive maintenance based on anomaly detection using deep learning for
   air production unit in the railway industry**, IEEE DSAA 2021.
   [Official conference program](https://dsaa.co/dsaa2021/program/special-session.html)
   and [UCI introductory-paper record](https://archive.ics.uci.edu/dataset/791/metropt+3+dataset).
   Relevant application precedent. IntelliGuard starts with simpler CPU baselines;
   no performance comparison is made without reproducing its protocol.
4. Liu, F. T., Ting, K. M., and Zhou, Z.-H. (2008). **Isolation Forest**, ICDM.
   [DOI: 10.1109/ICDM.2008.17](https://doi.org/10.1109/ICDM.2008.17).
   Random isolation offers an efficient multivariate baseline. Feature engineering
   and temporal evaluation remain necessary when applying it to process streams.
5. Schölkopf and colleagues (2001). **Estimating the support of a high-dimensional
   distribution**, Neural Computation.
   [PubMed record](https://pubmed.ncbi.nlm.nih.gov/11440593/).
   A one-class boundary is a model of reference support, not a classifier of attack
   cause. Kernel scaling and fitting cost motivate capped training samples.
6. Breunig, M. M., Kriegel, H.-P., Ng, R. T., and Sander, J. (2000). **LOF:
   Identifying Density-Based Local Outliers**, SIGMOD.
   [Author-hosted paper](https://www.dbs.ifi.lmu.de/Publikationen/Papers/LOF.pdf).
   Local density can capture deviations hidden by global thresholds, but feature
   dimension and sampling influence neighborhoods. Use novelty mode for held-out
   scoring, not ordinary training-set LOF outputs.

Related provenance caution: **The MetroPT dataset for predictive maintenance**,
Scientific Data (2022), [DOI 10.1038/s41597-022-01877-3](https://www.nature.com/articles/s41597-022-01877-3),
describes a 2022 MetroPT collection. It must not be silently substituted for UCI's
2020 MetroPT-3 release or used to transplant its failure intervals. Dataset names
alone are insufficient to establish identical data.

Research opportunity: a transparent comparison of statistical and multivariate
methods with documented temporal splits, alert suppression, false-alert exposure,
and per-event detection. A publication would still need stronger ablations,
event-level uncertainty analysis and broader independent assets. Novelty and
acceptance are not assured by implementing the platform.
