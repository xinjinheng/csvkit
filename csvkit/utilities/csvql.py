#!/usr/bin/env python
"""
Distributed CSV Query Language tool with support for large-scale CSV processing.
"""

import os
import sys
import argparse
import json
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from pyarrow import dataset
from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy import Column, Integer, String, Float, Date, DateTime
from sqlalchemy.orm import sessionmaker
import tempfile
import hashlib

class CSVQLUtility:
    """
    Distributed CSV query engine supporting large-scale data processing.
    """
    
    def __init__(self):
        self.argparser = self._create_argparser()
        self.args = self.argparser.parse_args()
        self.temp_dir = tempfile.mkdtemp()
    
    def _create_argparser(self):
        """Create argument parser."""
        parser = argparse.ArgumentParser(
            description='Distributed CSV Query Language tool for large-scale CSV processing'
        )
        
        parser.add_argument(
            'input_paths', metavar='FILE', nargs='*',
            help='The CSV file(s) to operate on. Can be local files or URLs.'
        )
        
        parser.add_argument(
            '--query', '-q', dest='query',
            help='SQL query to execute. Use --query-file for large queries.'
        )
        
        parser.add_argument(
            '--query-file', '-f', dest='query_file',
            help='Path to a file containing the SQL query.'
        )
        
        parser.add_argument(
            '--dialect', '-d', dest='dialect', default='sqlite',
            help='SQL dialect to use (default: sqlite).'
        )
        
        parser.add_argument(
            '--engine', '-e', dest='engine', default='sqlite:///:memory:',
            help='Database engine connection string (default: in-memory SQLite).'
        )
        
        parser.add_argument(
            '--chunk-size', '-c', dest='chunk_size', type=int, default=100000,
            help='Chunk size for processing large files (default: 100,000 rows).'
        )
        
        parser.add_argument(
            '--cache-dir', '-C', dest='cache_dir',
            help='Directory to cache intermediate results (default: temporary directory).'
        )
        
        parser.add_argument(
            '--no-cache', '-n', dest='no_cache', action='store_true',
            help='Disable caching of intermediate results.'
        )
        
        parser.add_argument(
            '--verbose', '-v', dest='verbose', action='store_true',
            help='Enable verbose output.'
        )
        
        parser.add_argument(
            '--output', '-o', dest='output', default='-',
            help='Output file path (default: stdout).'
        )
        
        parser.add_argument(
            '--output-format', '-O', dest='output_format', default='csv',
            choices=['csv', 'parquet', 'json'],
            help='Output format (default: csv).'
        )
        
        return parser
    
    def _load_query(self):
        """Load query from command line or file."""
        if self.args.query:
            return self.args.query
        elif self.args.query_file:
            with open(self.args.query_file, 'r') as f:
                return f.read()
        else:
            self.argparser.error('Either --query or --query-file must be specified.')
    
    def _hash_file(self, file_path):
        """Generate a hash for a file to use as cache key."""
        hasher = hashlib.sha256()
        with open(file_path, 'rb') as f:
            for chunk in iter(lambda: f.read(4096), b''):
                hasher.update(chunk)
        return hasher.hexdigest()
    
    def _load_csv_to_arrow(self, file_path):
        """Load CSV file into Arrow format for efficient processing."""
        # Check if file is already cached
        cache_file = None
        if not self.args.no_cache:
            cache_dir = self.args.cache_dir or self.temp_dir
            file_hash = self._hash_file(file_path)
            cache_file = os.path.join(cache_dir, f'{file_hash}.parquet')
            
            if os.path.exists(cache_file):
                if self.args.verbose:
                    print(f"Using cached version of {file_path}", file=sys.stderr)
                return pq.read_table(cache_file)
        
        # Load CSV in chunks and convert to Arrow
        if self.args.verbose:
            print(f"Loading {file_path}", file=sys.stderr)
        
        df_chunks = pd.read_csv(
            file_path,
            chunksize=self.args.chunk_size,
            low_memory=False
        )
        
        arrow_chunks = []
        for i, chunk in enumerate(df_chunks):
            if self.args.verbose:
                print(f"  Processing chunk {i+1}", file=sys.stderr)
            arrow_chunks.append(pa.Table.from_pandas(chunk))
        
        # Combine chunks
        table = pa.concat_tables(arrow_chunks)
        
        # Cache the result
        if cache_file:
            os.makedirs(os.path.dirname(cache_file), exist_ok=True)
            pq.write_table(table, cache_file)
        
        return table
    
    def _create_temp_table(self, engine, table_name, arrow_table):
        """Create a temporary table from Arrow table."""
        if self.args.verbose:
            print(f"Creating table {table_name}", file=sys.stderr)
        
        # Convert Arrow table to pandas DataFrame for SQL insertion
        df = arrow_table.to_pandas()
        
        # Write to database
        df.to_sql(
            table_name,
            engine,
            if_exists='replace',
            index=False
        )
    
    def _get_table_name(self, file_path):
        """Generate a table name from file path."""
        base_name = os.path.basename(file_path)
        table_name = os.path.splitext(base_name)[0]
        # Make it SQL-safe
        table_name = table_name.replace('-', '_').replace('.', '_')
        return table_name
    
    def execute_query(self):
        """Execute the SQL query on CSV files."""
        # Load query
        query = self._load_query()
        
        # Initialize database engine
        if self.args.verbose:
            print(f"Initializing database engine: {self.args.engine}", file=sys.stderr)
        
        engine = create_engine(self.args.engine)
        
        # Load all input files
        for file_path in self.args.input_paths:
            arrow_table = self._load_csv_to_arrow(file_path)
            table_name = self._get_table_name(file_path)
            self._create_temp_table(engine, table_name, arrow_table)
        
        # Execute query
        if self.args.verbose:
            print("Executing query...", file=sys.stderr)
        
        result_df = pd.read_sql_query(query, engine)
        
        # Write output
        if self.args.verbose:
            print(f"Writing results ({len(result_df)} rows)", file=sys.stderr)
        
        if self.args.output == '-':
            output_file = sys.stdout
        else:
            output_file = self.args.output
        
        if self.args.output_format == 'csv':
            result_df.to_csv(output_file, index=False)
        elif self.args.output_format == 'parquet':
            result_df.to_parquet(output_file, index=False)
        elif self.args.output_format == 'json':
            result_df.to_json(output_file, orient='records', lines=True)
        
        return result_df
    
    def main(self):
        """Main entry point."""
        try:
            self.execute_query()
            return 0
        except Exception as e:
            print(f"Error: {e}", file=sys.stderr)
            return 1
        finally:
            # Clean up temporary directory if we created it
            if not self.args.cache_dir:
                import shutil
                shutil.rmtree(self.temp_dir)

def launch_new_instance():
    """Launch a new instance of CSVQLUtility."""
    utility = CSVQLUtility()
    sys.exit(utility.main())

if __name__ == '__main__':
    launch_new_instance()
