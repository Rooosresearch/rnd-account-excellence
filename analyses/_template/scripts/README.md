# scripts/

Optional Python scripts for calculations that must be done the same way every
time (for example, a fixed formula applied across many rows).

Rules, because analyses run in Claude's sandbox through the API:

- No internet access. Scripts cannot call APIs, dashboards or download data.
  They work only on the uploaded files.
- No package installs. Use only the preinstalled libraries, including:
  pandas, numpy, scipy, scikit-learn, statsmodels, matplotlib, seaborn,
  openpyxl, xlsxwriter, xlrd, python-docx, python-pptx, pyarrow.
- Read inputs from the paths given to the script as arguments; do not hard-code paths.
- Keep each script small and named for what it does (e.g. `fill_rate_by_ssp.py`).
- The whole analysis folder must stay under 30 MB.
