#!/bin/bash

# This script downloads the dataset with Zenodo ID 15707640.
# It uses the 'zenodo-get' pip package.

ZENODO_ID="15707640"
OUTPUT_DIR="data"
REQUIRED_GB=150
# Required space in kilobytes (150 GB * 1024 MB/GB * 1024 KB/MB)
REQUIRED_KB=$((REQUIRED_GB * 1024 * 1024))

# Check if zenodo-get is installed
if ! command -v zenodo_get &> /dev/null
then
    echo "Error: 'zenodo_get' command not found."
    echo "Please install it first by running: pip install zenodo-get"
    exit 1
fi

# Check available disk space in the current directory's partition
AVAILABLE_KB=$(df -k . | tail -1 | awk '{print $4}')

if [ "$AVAILABLE_KB" -lt "$REQUIRED_KB" ]; then
    AVAILABLE_GB=$((AVAILABLE_KB / 1024 / 1024))
    echo "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!" >&2
    echo "!!! WARNING: Insufficient disk space." >&2
    echo "!!! Required: ~${REQUIRED_GB} GB, Available: ~${AVAILABLE_GB} GB." >&2
    echo "!!! The download will continue, but may fail." >&2
    echo "!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!" >&2
    echo "" >&2 # Add a newline for spacing
fi


# Create the output directory if it doesn't exist
mkdir -p "$OUTPUT_DIR"

echo "Starting download for Zenodo record: $ZENODO_ID into directory '$OUTPUT_DIR'"
echo "This may take some time depending on the dataset size and your internet connection."

# Execute the download command
zenodo_get -o "$OUTPUT_DIR" "$ZENODO_ID"

echo "Download complete."
echo "Files have been downloaded to the '$OUTPUT_DIR' directory."

