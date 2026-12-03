# Reproducibility

- Verify an unmodified Git checkout with 'shasum -a 256 -c MANIFEST.sha256'.
- Rebuild the public package and run the [clean core tests](INSTALL.md).
- Follow the [paper build](paper/v1.5/README_BUILD.md) to compile the supplied LaTeX and vector figures offline. A different TeX engine can change PDF bytes.
- Compare the paper with the [public ME01 evidence](evidence/README.md) and its cited archival scopes. The publication includes aggregate results and the data used for the figures.
- The full scientific replay requires the frozen ME01 configuration, registered dependencies, research bank, authorized historical C components and isolated evaluator. Some of these inputs are held separately. The local ME01 replay matched 48/48 tuples of status, value and path on world 101 using C and D. It did not rerun every latency measurement, receipt field, or language case. Independent replication remains pending.

Installation tests and demonstration invocations performed during publication are packaging checks. The archived research measurements and outcomes are unchanged.
