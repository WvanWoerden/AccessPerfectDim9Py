# Perfect forms dimension 9 - NetCDF Data Utility

This repository contains a set of scripts to download and query a large multi-file NetCDF dataset of all perfect quadratic forms in dimension 9, available on [Zenodo](https://zenodo.org/records/15707640). 
This utility is part of:

> The lattice packing problem in dimension 9 by Voronoi's algorithm by Mathieu Dutour Sikirić and Wessel van Woerden,

available at [arXiv](https://arxiv.org/abs/2508.20719).

## Features

-   **Data Downloader**: A simple bash script to download the ~150GB dataset from Zenodo.
-   **CLI Querier**: A Python-based command-line interface to query the data without loading the entire dataset into memory.
-   **Multiple Query Modes**:
    -   `get`: Fetch one or more full data records by their global index.
    -   `find-index`: Find the global indices of records based on a variable's value or value range.
    -   `find`: Fetch full data records that match a specific value or value range.
    -   `stats`: Compute a bincount (frequency map) for specific variables.

## Prerequisites

-   A Unix-like environment (Linux, macOS, WSL on Windows).
-   [Python 3.6+](https://www.python.org/downloads/) and `pip`.
-   Approximately 150 GB of free disk space for the data.

## Installation & Setup

1.  **Clone the repository:**
```bash
git clone <repository_url>
cd <repository_directory>
```
2.  **Install required Python packages:**
```bash
pip install zenodo-get netcdf4 numpy
```
## Usage

### Step 1: Download the Data

First, you need to download the dataset from Zenodo. The provided bash script automates this process.

Run the following command in your terminal:

```bash
chmod +x download_data.sh
./download_data.sh
```

This will:
1.  Check if you have `zenodo-get` installed.
2.  Warn you if you have less than 150 GB of available disk space.
3.  Create a `data/` directory.
4.  Download all the dataset files into the `data/` directory.

### Step 2: Query the Data

Once the data is downloaded, you can use `AccessForms.py` to query it. The script must be run from the root directory of this project (the same directory where the `data/` folder is located).

The script expects the NetCDF files (`perfect_0000.nc` to `perfect_0063.nc`) to be inside the `data/` directory.

**Command Structure:**
```bash
python3 AccessForms.py <command> <args...>
```

---

#### **`get` Command**

Fetches full data records for one or more specified global indices. The output is a JSON array.

* **Usage:** `python3 AccessForms.py get <index1> [index2] ...`
* **Example (single index):**
    ```bash
    python3 AccessForms.py get 12345
    ```
* **Example (multiple indices):**
    ```bash
    python3 AccessForms.py get 12345 54321 98765
    ```
---

#### **`find-index` Command**

Finds the global indices of records where a variable's value matches a specific value or falls within a range. The output is a space-separated list of indices.

* **Usage:** `python3 AccessForms.py find-index <variable> <value1> [value2]`
* **Example (exact value match):**
    ```bash
    python3 AccessForms.py find-index scale 88
    ```
* **Example (range search):**
    ```bash
    python3 AccessForms.py find-index minQ 70 75
    ```
---

#### **`find` Command**

Fetches the full data records that match a specific value or fall within a range. The output is a JSON array of matching records.

* **Usage:** `python3 AccessForms.py find <variable> <value1> [value2]`
* **Example (exact value match):**
    ```bash
    python3 AccessForms.py find scale 88
    ```
* **Example (range search):**
    ```bash
    python3 AccessForms.py find minQ 70 75
    ```
---

#### **`stats` Command**

Generates a bincount (a frequency map) for a given variable. The output is a JSON object where keys are the variable values and values are their counts.

* **Supported Variables:** `minQ`, `autQ`, `scale`
* **Usage:** `python3 AccessForms.py stats <variable>`
* **Example:**
    ```bash
    python3 AccessForms.py stats minQ
    ```
    
## Disclaimer

This utility was generated with the assistance of Google's Gemini.