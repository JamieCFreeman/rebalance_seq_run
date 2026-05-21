#!/usr/bin/env python3
"""
Extract sequencing metrics from MultiQC report and calculate scaling factors
for rebalancing pool composition to achieve equal sample representation.

Steps:
1. Extract total input reads for each library from Trimmer Metrics table
2. Calculate actual proportion of reads for each library
3. Calculate desired proportion (equal representation)
4. Calculate scaling factors to adjust loading amounts
5. Export results to TSV file
6. Optionally generate visualizations with R script
"""

import re
import pandas as pd
import argparse
import subprocess
import sys
from pathlib import Path
from html.parser import HTMLParser


class TrimmingMetricsParser(HTMLParser):
    """Parse HTML table to extract Trimmer Metrics data."""
    
    def __init__(self):
        super().__init__()
        self.in_trimmer_table = False
        self.in_tbody = False
        self.in_row = False
        self.in_cell = False
        self.current_row = []
        self.current_cell = []
        self.all_rows = []
        self.headers = []
        self.found_headers = False
        self.skip_first_col = True  # Skip sorthandle column
        
    def handle_starttag(self, tag, attrs):
        attrs_dict = dict(attrs)
        
        # Look for the Trimmer Metrics table
        if tag == 'table' and attrs_dict.get('id') == 'dragen-trimmer-metrics-table':
            self.in_trimmer_table = True
        
        if not self.in_trimmer_table:
            return
            
        if tag == 'tbody':
            self.in_tbody = True
        elif tag == 'tr':
            self.in_row = True
            self.current_row = []
        elif tag in ['td', 'th']:
            self.in_cell = True
            self.current_cell = []
    
    def handle_endtag(self, tag):
        if not self.in_trimmer_table:
            return
            
        if tag == 'table':
            self.in_trimmer_table = False
        elif tag == 'tbody':
            self.in_tbody = False
        elif tag == 'tr':
            self.in_row = False
            if self.current_row:
                if not self.found_headers:
                    self.headers = self.current_row
                    self.found_headers = True
                else:
                    self.all_rows.append(self.current_row)
        elif tag in ['td', 'th']:
            self.in_cell = False
            cell_text = ''.join(self.current_cell).strip()
            # Skip sorthandle column
            if not (cell_text == '||' or cell_text == ''):
                self.current_row.append(cell_text)
    
    def handle_data(self, data):
        if self.in_cell:
            self.current_cell.append(data)


def extract_metrics_from_html(html_file):
    """Extract Trimmer Metrics table from MultiQC HTML report."""
    with open(html_file, 'r', encoding='utf-8') as f:
        content = f.read()
    
    parser = TrimmingMetricsParser()
    parser.feed(content)
    
    if not parser.headers or not parser.all_rows:
        raise ValueError("Could not find Trimmer Metrics table in HTML file")
    
    # Find the index of 'Total input reads' column
    try:
        total_reads_idx = parser.headers.index('Total input reads')
    except ValueError:
        # Headers might have extra formatting, search more carefully
        total_reads_idx = None
        for i, h in enumerate(parser.headers):
            if 'Total input reads' in h:
                total_reads_idx = i
                break
    
    if total_reads_idx is None:
        raise ValueError("'Total input reads' column not found in Trimmer Metrics")
    
    # Extract sample names (first column) and total reads
    data = []
    for row in parser.all_rows:
        if len(row) > total_reads_idx:
            sample_name = row[0]
            try:
                reads = float(row[total_reads_idx])
                if reads > 0:  # Only include samples with reads
                    data.append({'Sample': sample_name, 'Total_input_reads': int(reads)})
            except (ValueError, IndexError):
                pass
    
    return pd.DataFrame(data)


def calculate_scaling_factors(df):
    """
    Calculate scaling factors for rebalancing pool composition.
    
    Parameters:
    -----------
    df : pd.DataFrame
        DataFrame with 'Sample' and 'Total_input_reads' columns
    
    Returns:
    --------
    df : pd.DataFrame
        DataFrame with scaling factor calculations
    """
    # Step 2: Calculate actual proportion of reads
    total_reads = df['Total_input_reads'].sum()
    df['Actual_proportion'] = df['Total_input_reads'] / total_reads
    
    # Step 3: Calculate desired proportion (equal representation)
    num_libraries = len(df)
    df['Desired_proportion'] = 1.0 / num_libraries
    
    # Step 4: Calculate scaling factor
    # Scaling factor = Desired proportion / Actual proportion
    df['Scaling_factor'] = df['Desired_proportion'] / df['Actual_proportion']
    
    # Round scaling factors to reasonable precision
    df['Scaling_factor'] = df['Scaling_factor'].round(4)
    
    return df


def main():
    """Main execution function."""
    parser = argparse.ArgumentParser(
        description='Extract metrics from MultiQC report and calculate scaling factors',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog='''
Examples:
  # Basic usage with auto-detected multiqc file
  python calculate_scaling_factors.py
  
  # Specify multiqc file and output prefix
  python calculate_scaling_factors.py -m report.html -p my_analysis
  
  # Skip visualization
  python calculate_scaling_factors.py -m report.html --no-visualize
        '''
    )
    parser.add_argument(
        '-m', '--multiqc',
        type=str,
        help='Path to MultiQC HTML report file. If not provided, auto-detects *multiqc_report.html',
        default=None
    )
    parser.add_argument(
        '-p', '--prefix',
        type=str,
        default='',
        help='Prefix for output file names (default: no prefix)'
    )
    parser.add_argument(
        '--no-visualize',
        action='store_true',
        help='Skip running visualization R script'
    )
    
    args = parser.parse_args()
    
    # Find the MultiQC report
    if args.multiqc:
        html_file = Path(args.multiqc)
        if not html_file.exists():
            print(f"Error: File not found: {html_file}")
            sys.exit(1)
    else:
        # Auto-detect multiqc file
        script_dir = Path(__file__).parent
        html_files = list(script_dir.glob('*multiqc_report.html'))
        
        if not html_files:
            print("Error: No MultiQC HTML report found in current directory")
            print("Please specify a file with: -m/--multiqc <path_to_report.html>")
            sys.exit(1)
        
        html_file = html_files[0]
    
    # Create output prefix with underscore separator if provided
    output_prefix = f"{args.prefix}_" if args.prefix else ""
    
    print(f"Processing: {html_file.name}")
    
    # Extract metrics from HTML
    print("Extracting metrics from HTML...")
    df = extract_metrics_from_html(html_file)
    print(f"Found {len(df)} samples")
    
    # Calculate scaling factors
    print("Calculating scaling factors...")
    df = calculate_scaling_factors(df)
    
    # Display results
    print("\n" + "="*80)
    print("Scaling Factors for Equal Sample Representation")
    print("="*80)
    print(df.to_string(index=False))
    print("="*80)
    
    # Export to TSV
    output_file = Path(html_file).parent / f'{output_prefix}scaling_factors.tsv'
    df.to_csv(output_file, sep='\t', index=False, float_format='%.4f')
    print(f"\nResults exported to: {output_file}")
    
    # Print summary statistics
    print("\nSummary Statistics:")
    print(f"Total reads across all samples: {df['Total_input_reads'].sum():,}")
    print(f"Average reads per sample: {df['Total_input_reads'].mean():,.0f}")
    print(f"Min scaling factor: {df['Scaling_factor'].min():.4f}")
    print(f"Max scaling factor: {df['Scaling_factor'].max():.4f}")
    
    # Run visualization script if not disabled
    if not args.no_visualize:
        print("\n" + "="*80)
        print("Generating visualizations...")
        print("="*80)
        
        script_dir = Path(__file__).parent
        r_script = script_dir / 'visualize_scaling_factors.R'
        
        if not r_script.exists():
            print(f"Warning: R script not found: {r_script}")
            print("Skipping visualization. Make sure visualize_scaling_factors.R is in the same directory.")
        else:
            try:
                # Call R script with the TSV file and prefix as arguments
                cmd = ['Rscript', str(r_script), str(output_file), args.prefix]
                result = subprocess.run(cmd, cwd=script_dir, capture_output=True, text=True)
                
                if result.returncode == 0:
                    print(result.stdout)
                    print("Visualization complete!")
                else:
                    print(f"Error running R script:")
                    print(result.stderr)
                    sys.exit(1)
            except FileNotFoundError:
                print("Error: Rscript not found. Make sure R is installed and in PATH")
                sys.exit(1)


if __name__ == '__main__':
    main()
