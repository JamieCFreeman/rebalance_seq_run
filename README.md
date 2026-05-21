## Purpose

From a test pool of sequencing results, generate a set of scaling factors based on actual sequencing output per library to rebalance the pooling and obtain an equal number of reads per library. 

## Workflow

For a MultiQC report file:
1. Extract the total input reads for each library in the "Trimmer Metrics" table.
2. Calculate the actual proportion of reads for each library as: reads_per_library / total_reads
3. Calculate the desired proportion of reads for each library as: 1 / number_of_libraries
4. Calculate a scaling factor to correct loading amount of each library to get equal representation in the next run.
5. Export results as a TSV file.
6. Generate visualization plots of read distribution and scaling factors using R.

## Prerequisites

### Python
- pandas
- pathlib (standard library)

### R
- ggplot2
- dplyr
- gridExtra
- grid

Install R packages with:
```R
install.packages(c("ggplot2", "dplyr", "gridExtra"))
```

## Usage

### Step 1: Calculate Scaling Factors and Generate Plots

Place your MultiQC HTML report (`*multiqc_report.html`) in this directory, then run:

```bash
# Basic usage (auto-detects MultiQC report, no prefix)
python calculate_scaling_factors.py

# Specify MultiQC file explicitly
python calculate_scaling_factors.py -m /path/to/report.html

# Add a prefix to all output file names
python calculate_scaling_factors.py -p my_analysis

# Skip visualization step
python calculate_scaling_factors.py --no-visualize

# Combined example
python calculate_scaling_factors.py -m M011047_multiqc_report.html -p experiment_001
```

**Output files:**
- `{prefix}scaling_factors.tsv` - Table with scaling factors for each sample
- `{prefix}scaling_factors_visualization.png` - Combined 4-panel figure
- `{prefix}total_input_reads_histogram.png` - Distribution of reads per sample
- `{prefix}scaling_factors_histogram.png` - Distribution of scaling factors
- `{prefix}reads_vs_scaling_factor.png` - Scatter plot showing relationship
- `{prefix}reads_boxplot.png` - Box plot identifying outliers

The Python script automatically calls the R visualization script unless `--no-visualize` is specified.

### Command Line Arguments

```
-m, --multiqc MULTIQC
    Path to MultiQC HTML report file. If not provided, auto-detects
    *multiqc_report.html in the current directory.

-p, --prefix PREFIX
    Prefix for all output file names. If provided, files will be named as
    {prefix}_{filename}. Default: no prefix (files are named as {filename})

--no-visualize
    Skip running the R visualization script. Only the TSV file will be generated.

-h, --help
    Show help message and exit.
```

### Alternative: Run Visualization Manually

If you only want to generate visualizations from an existing TSV file:

```bash
# Use default filename
Rscript visualize_scaling_factors.R

# Specify custom TSV file and prefix
Rscript visualize_scaling_factors.R scaling_factors.tsv my_prefix
```

## Output Interpretation

### Scaling Factor Values

- **Scaling factor < 1.0**: Reduce loading amount (sample was over-represented)
- **Scaling factor ≈ 1.0**: No adjustment needed (sample was well-represented)
- **Scaling factor > 1.0**: Increase loading amount (sample was under-represented)

### Example

If a sample has:
- Total input reads: 1,000,000
- Scaling factor: 0.5
- **Action**: Load at 50% of current amount in next run

If a sample has:
- Total input reads: 100,000
- Scaling factor: 10.0
- **Action**: Load at 10× current amount in next run

## Notes

- Samples with very few reads (< 1000) may show extreme scaling factors—consider whether they should be rerun or excluded
- The scaling factors assume equal loading volume; adjust based on your laboratory's constraints
- Results are rounded to 4 decimal places for practical application