# This utility function was generated with the help of Gemini.

import netCDF4
import numpy as np
import os
import argparse
import json
import sys

class NetCDFHandler:
    """
    A class to efficiently handle and query large NetCDF files.
    """

    def __init__(self, file_paths):
        """
        Initializes the NetCDFHandler with a list of file paths.

        Args:
            file_paths (list): A list of strings, where each string is a path to a NetCDF file.
        """
        self.file_paths = file_paths
        self.datasets = [netCDF4.Dataset(fp) for fp in self.file_paths]
        self.variables = self._get_variables()
        self._file_layout = self._calculate_file_layout()
        self.total_records = self._file_layout[-1] if self._file_layout else 0

    def _get_variables(self):
        """
        Retrieves the list of variables from the first NetCDF file.
        Assumes all files have the same variables.
        """
        if not self.datasets:
            return []
        return list(self.datasets[0].variables.keys())

    def _calculate_file_layout(self):
        """
        Calculates the cumulative record count across files. This allows for
        on-the-fly calculation of which file a global index belongs to.
        """
        cumulative_counts = []
        total = 0
        for ds in self.datasets:
            num_records = len(ds.dimensions['number_ctype'])
            total += num_records
            cumulative_counts.append(total)
        return cumulative_counts
    
    def _find_file_for_index(self, index):
        """
        Finds the file index and local index for a given global index.
        """
        if not (0 <= index < self.total_records):
            raise IndexError(f"Global index {index} out of range.")

        # Find the correct file by checking against cumulative record counts
        for i, cum_count in enumerate(self._file_layout):
            if index < cum_count:
                file_idx = i
                # Calculate local index relative to the start of the current file
                start_of_file_global_idx = self._file_layout[i-1] if i > 0 else 0
                local_idx = index - start_of_file_global_idx
                return file_idx, local_idx
        
        # This part should not be reachable due to the initial check
        raise RuntimeError("Could not determine file for index.")


    def get_data_by_index(self, index):
        """
        Retrieves all variable data for a given global index.

        Args:
            index (int): The global index along the 'number_ctype' dimension.

        Returns:
            dict: A dictionary where keys are variable names and values are the corresponding data.
        """
        file_idx, local_idx = self._find_file_for_index(index)
        dataset = self.datasets[file_idx]
        
        data = {}
        for var_name in self.variables:
            data[var_name] = dataset.variables[var_name][local_idx]
        return data

    def find_indices_by_value(self, variable_name, value, chunk_size=4096):
        """
        Finds all global indices where a variable has a specific value.
        Reads data in chunks for efficiency.

        Args:
            variable_name (str): The name of the variable to search.
            value: The value to match.
            chunk_size (int): The number of records to process at a time.

        Returns:
            list: A list of global indices that match the criteria.
        """
        if variable_name not in self.variables:
            raise ValueError(f"Variable '{variable_name}' not found.")

        matching_indices = []
        global_offset = 0
        value_np = np.array(value)

        for ds in self.datasets:
            num_records = len(ds.dimensions['number_ctype'])
            var = ds.variables[variable_name]

            for i in range(0, num_records, chunk_size):
                end = min(i + chunk_size, num_records)
                chunk_data = var[i:end]

                # Use vectorized numpy operations to find matches in the chunk
                if chunk_data.ndim > 1:
                    # For multi-dimensional variables like 'uid' or 'form'
                    axis_to_compare = tuple(range(1, chunk_data.ndim))
                    local_matches = np.where(np.all(chunk_data == value_np, axis=axis_to_compare))[0]
                else:
                    # For 1D variables
                    local_matches = np.where(chunk_data == value_np)[0]

                # Convert chunk-local indices to global indices
                for match_idx in local_matches:
                    matching_indices.append(global_offset + i + match_idx)
            
            global_offset += num_records
            
        return matching_indices

    def find_indices_by_range(self, variable_name, min_value, max_value, chunk_size=4096):
        """
        Finds all global indices where a variable's value is within a given range.
        Reads data in chunks for efficiency.

        Args:
            variable_name (str): The name of the variable to search.
            min_value: The minimum value of the range (inclusive).
            max_value: The maximum value of the range (inclusive).
            chunk_size (int): The number of records to process at a time.

        Returns:
            list: A list of global indices that match the criteria.
        """
        if variable_name not in self.variables:
            raise ValueError(f"Variable '{variable_name}' not found.")
        
        var_info = self.datasets[0].variables[variable_name]
        if 'number_ctype' not in var_info.dimensions or len(var_info.dimensions) > 1:
            raise ValueError("Range search is only supported for 1D variables along 'number_ctype'.")

        matching_indices = []
        global_offset = 0

        for ds in self.datasets:
            num_records = len(ds.dimensions['number_ctype'])
            var = ds.variables[variable_name]

            for i in range(0, num_records, chunk_size):
                end = min(i + chunk_size, num_records)
                chunk_data = var[i:end]
                
                # Use vectorized numpy operations to find matches in the chunk
                local_matches = np.where((chunk_data >= min_value) & (chunk_data <= max_value))[0]

                # Convert chunk-local indices to global indices
                for match_idx in local_matches:
                    matching_indices.append(global_offset + i + match_idx)
            
            global_offset += num_records
            
        return matching_indices

    def get_bincount(self, variable_name, chunk_size=4096):
        """
        Calculates the bincount (frequency map) for a given variable.

        Args:
            variable_name (str): The name of the variable.
            chunk_size (int): The number of records to process at a time.

        Returns:
            dict: A dictionary where keys are the unique values and values are their counts.
        """
        allowed_vars = ['minQ', 'autQ', 'scale']
        if variable_name not in allowed_vars:
            raise ValueError(f"Bincount is only supported for: {', '.join(allowed_vars)}.")

        counts = {}
        for ds in self.datasets:
            num_records = len(ds.dimensions['number_ctype'])
            var = ds.variables[variable_name]
            for i in range(0, num_records, chunk_size):
                end = min(i + chunk_size, num_records)
                chunk_data = var[i:end]
                for value in chunk_data:
                    native_value = value.item()
                    counts[native_value] = counts.get(native_value, 0) + 1
        return counts

    def close(self):
        """
        Closes all the NetCDF files.
        """
        for ds in self.datasets:
            ds.close()

def main():
    """
    Main function to handle CLI arguments and execute the corresponding
    NetCDFHandler methods.
    """
    parser = argparse.ArgumentParser(
        description="A CLI to query a collection of NetCDF files.",
        formatter_class=argparse.RawTextHelpFormatter
    )
    subparsers = parser.add_subparsers(dest='command', required=True, help='Available commands')

    # --- GET command ---
    parser_get = subparsers.add_parser('get', help='Get all data for one or more specific global indices.')
    parser_get.add_argument('indices', type=int, nargs='+', help='One or more global indices to retrieve.')

    # --- FIND-INDEX command ---
    parser_find_index = subparsers.add_parser(
        'find-index',
        help='Find indices by value or range.\n\n'
             'Examples:\n'
             '  - Exact value: python %(prog)s find-index scale 88\n'
             '  - Range:       python %(prog)s find-index minQ 65 70\n'
             '  - Array value: python %(prog)s find-index uid "9455653592983558682,10518550525811939667"',
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser_find_index.add_argument('variable', type=str, help='The name of the variable to search.')
    parser_find_index.add_argument('values', nargs='+', help='The value(s) to search for. One for exact match, two for range.')

    # --- FIND command ---
    parser_find = subparsers.add_parser(
        'find',
        help='Find full data entries by value or range.\n\n'
             'Examples:\n'
             '  - Exact value: python %(prog)s find scale 88\n'
             '  - Range:       python %(prog)s find minQ 65 70',
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser_find.add_argument('variable', type=str, help='The name of the variable to search.')
    parser_find.add_argument('values', nargs='+', help='The value(s) to search for. One for exact match, two for range.')
    
    # --- STATS command ---
    parser_stats = subparsers.add_parser(
        'stats', 
        help='Get a bincount of a variable.',
        formatter_class=argparse.RawTextHelpFormatter
    )
    parser_stats.add_argument('variable', type=str, help='The variable to analyze.')

    # --- Dynamically add available variables to help text ---
    
    # Generate potential file paths and filter for existing ones
    potential_file_paths = [f'data/perfect_{i:04d}.nc' for i in range(64)]
    file_paths = [fp for fp in potential_file_paths if os.path.exists(fp)]
    
    # Warn if some files are missing
    if len(file_paths) < len(potential_file_paths):
        print(f"Warning: Only {len(file_paths)}/{len(potential_file_paths)} files were found. The data may be incomplete.", file=sys.stderr)
    
    # Exit if no data files are found at all
    if not file_paths:
        print("Error: No data files found in the current directory. Exiting.", file=sys.stderr)
        sys.exit(1)

    # Initialize handler to get variable list for help text
    handler = NetCDFHandler(file_paths)
    
    all_vars = handler.variables
    stats_vars = ['minQ', 'autQ', 'scale']
    find_help_epilog = f"\nAvailable variables:\n  {', '.join(all_vars)}"
    stats_help_epilog = f"\nAvailable variables for stats:\n  {', '.join(stats_vars)}"
    
    subparsers.choices['find-index'].epilog = find_help_epilog
    subparsers.choices['find'].epilog = find_help_epilog
    subparsers.choices['stats'].epilog = stats_help_epilog
    
    args = parser.parse_args()

    try:
        if args.command == 'get':
            all_data = []
            for index in args.indices:
                data = handler.get_data_by_index(index)
                serializable_data = {k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in data.items()}
                all_data.append(serializable_data)
            print(json.dumps(all_data, indent=2))

        elif args.command == 'stats':
            bincounts = handler.get_bincount(args.variable)
            print(json.dumps(bincounts, indent=2, sort_keys=True))

        elif args.command == 'find-index' or args.command == 'find':
            variable_name = args.variable
            values = args.values
            variable = handler.datasets[0].variables[variable_name]
            dtype = variable.dtype
            indices = []

            if len(values) == 1:
                value_str = values[0]
                if variable.ndim > 1 or 'sd' in variable.dimensions or 'hd' in variable.dimensions:
                    value_to_find = np.array(value_str.split(','), dtype=dtype)
                else:
                    value_to_find = np.array(value_str, dtype=dtype).item()
                indices = handler.find_indices_by_value(variable_name, value_to_find)
            
            elif len(values) == 2:
                min_val_str, max_val_str = values
                min_val = np.array(min_val_str, dtype=dtype).item()
                max_val = np.array(max_val_str, dtype=dtype).item()
                indices = handler.find_indices_by_range(variable_name, min_val, max_val)
            
            else:
                print(f"Error: Command requires 1 value for exact match or 2 for a range. Got {len(values)}.", file=sys.stderr)
                sys.exit(1)

            if args.command == 'find-index':
                print(*indices)
            else: # args.command == 'find'
                matching_data = []
                for index in indices:
                    data = handler.get_data_by_index(index)
                    serializable_data = {k: v.tolist() if isinstance(v, np.ndarray) else v for k, v in data.items()}
                    matching_data.append(serializable_data)
                print(json.dumps(matching_data, indent=2))

    except (ValueError, IndexError, RuntimeError, KeyError) as e:
        print(f"Error: {e}", file=sys.stderr)
        sys.exit(1)
    finally:
        handler.close()

if __name__ == '__main__':
    main()

