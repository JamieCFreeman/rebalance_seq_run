#!/usr/bin/env Rscript
# R script to visualize sequencing metrics and scaling factors
# Reads the scaling_factors.tsv file and generates histograms
# Usage: Rscript visualize_scaling_factors.R [tsv_file] [output_prefix]

library(ggplot2)
library(dplyr)
library(gridExtra)
library(grid)

# Get command line arguments
args <- commandArgs(trailingOnly = TRUE)

# Default values
tsv_file <- 'scaling_factors.tsv'
output_prefix <- ''

# Parse arguments
if (length(args) > 0) {
  tsv_file <- args[1]
}
if (length(args) > 1) {
  output_prefix <- args[2]
  if (output_prefix != '') {
    output_prefix <- paste0(output_prefix, '_')
  }
}

# Verify file exists
if (!file.exists(tsv_file)) {
  cat("Error: File not found:", tsv_file, "\n")
  quit(status = 1)
}

# Read the scaling factors file
cat("Reading:", tsv_file, "\n")
scaling_data <- read.delim(tsv_file)

# Print summary of the data
cat("Summary of Scaling Factors Data\n")
cat("================================\n")
cat("Number of samples:", nrow(scaling_data), "\n")
cat("Total input reads:", sum(scaling_data$Total_input_reads), "\n")
cat("Mean reads per sample:", mean(scaling_data$Total_input_reads), "\n")
cat("Median reads per sample:", median(scaling_data$Total_input_reads), "\n")
cat("Min reads:", min(scaling_data$Total_input_reads), "\n")
cat("Max reads:", max(scaling_data$Total_input_reads), "\n")
cat("Std dev:", sd(scaling_data$Total_input_reads), "\n\n")

# Create histogram of total input reads
p1 <- ggplot(scaling_data, aes(x = Total_input_reads)) +
  geom_histogram(bins = 30, fill = "steelblue", color = "black", alpha = 0.7) +
  labs(
    title = "Distribution of Total Input Reads per Sample",
    x = "Total Input Reads",
    y = "Number of Samples"
  ) +
  theme_minimal() +
  theme(
    plot.title = element_text(size = 14, face = "bold", hjust = 0.5),
    axis.title = element_text(size = 12, face = "bold")
  )

# Create histogram of scaling factors
p2 <- ggplot(scaling_data, aes(x = Scaling_factor)) +
  geom_histogram(bins = 30, fill = "coral", color = "black", alpha = 0.7) +
  labs(
    title = "Distribution of Scaling Factors",
    x = "Scaling Factor",
    y = "Number of Samples"
  ) +
  theme_minimal() +
  theme(
    plot.title = element_text(size = 14, face = "bold", hjust = 0.5),
    axis.title = element_text(size = 12, face = "bold")
  )

# Create scatter plot of reads vs scaling factor
p3 <- ggplot(scaling_data, aes(x = Total_input_reads, y = Scaling_factor)) +
  geom_point(size = 3, color = "darkgreen", alpha = 0.6) +
  labs(
    title = "Total Input Reads vs Scaling Factor",
    x = "Total Input Reads",
    y = "Scaling Factor"
  ) +
  theme_minimal() +
  theme(
    plot.title = element_text(size = 14, face = "bold", hjust = 0.5),
    axis.title = element_text(size = 12, face = "bold")
  )

# Create box plot of reads
p4 <- ggplot(scaling_data, aes(y = Total_input_reads)) +
  geom_boxplot(fill = "lightblue", color = "black", alpha = 0.7) +
  labs(
    title = "Box Plot of Total Input Reads",
    y = "Total Input Reads"
  ) +
  theme_minimal() +
  theme(
    plot.title = element_text(size = 14, face = "bold", hjust = 0.5),
    axis.text.x = element_blank(),
    axis.ticks.x = element_blank(),
    axis.title = element_text(size = 12, face = "bold")
  )

# Combine all plots
combined_plot <- arrangeGrob(p1, p2, p3, p4, ncol = 2)

# Save combined figure
combined_file <- paste0(output_prefix, 'scaling_factors_visualization.png')
png(combined_file, width = 1200, height = 900, res = 100)
grid.draw(combined_plot)
dev.off()

cat("Histogram saved as:", combined_file, "\n")

# Also save individual plots
file1 <- paste0(output_prefix, 'total_input_reads_histogram.png')
png(file1, width = 800, height = 600, res = 100)
print(p1)
dev.off()

file2 <- paste0(output_prefix, 'scaling_factors_histogram.png')
png(file2, width = 800, height = 600, res = 100)
print(p2)
dev.off()

file3 <- paste0(output_prefix, 'reads_vs_scaling_factor.png')
png(file3, width = 800, height = 600, res = 100)
print(p3)
dev.off()

file4 <- paste0(output_prefix, 'reads_boxplot.png')
png(file4, width = 800, height = 600, res = 100)
print(p4)
dev.off()

cat("Individual plots saved as:\n")
cat("  -", file1, "\n")
cat("  -", file2, "\n")
cat("  -", file3, "\n")
cat("  -", file4, "\n")

# Print scaling factor statistics
cat("\nScaling Factor Statistics\n")
cat("==========================\n")
cat("Mean scaling factor:", mean(scaling_data$Scaling_factor), "\n")
cat("Median scaling factor:", median(scaling_data$Scaling_factor), "\n")
cat("Min scaling factor:", min(scaling_data$Scaling_factor), "\n")
cat("Max scaling factor:", max(scaling_data$Scaling_factor), "\n")
cat("Std dev:", sd(scaling_data$Scaling_factor), "\n\n")

# Identify extreme samples
cat("Samples needing largest adjustment:\n")
cat("(Most under-represented - highest scaling factors)\n")
top_scale <- scaling_data %>% 
  top_n(5, Scaling_factor) %>% 
  arrange(desc(Scaling_factor)) %>%
  select(Sample, Total_input_reads, Scaling_factor)
print(top_scale, row.names = FALSE)

cat("\nSamples needing smallest adjustment:\n")
cat("(Most over-represented - lowest scaling factors)\n")
bottom_scale <- scaling_data %>% 
  top_n(-5, Scaling_factor) %>% 
  arrange(Scaling_factor) %>%
  select(Sample, Total_input_reads, Scaling_factor)
print(bottom_scale, row.names = FALSE)

cat("\nVisualization complete!\n")
