#!/usr/bin/env python

import sys
import json
import pandas as pd

import agate

from csvkit.cleanup import RowChecker
from csvkit.cli import CSVKitUtility
from csvkit.extensions.data_quality import QualityScorer, DataRepairer


class CSVClean(CSVKitUtility):
    description = 'Report and fix common errors in a CSV file.'
    override_flags = ['L', 'I']

    def add_arguments(self):
        self.argparser.add_argument(
            '--length-mismatch', dest='length_mismatch', action='store_true',
            help='Report data rows that are shorter or longer than the header row.')
        self.argparser.add_argument(
            '--empty-columns', dest='empty_columns', action='store_true',
            help='Report empty columns as errors.')
        self.argparser.add_argument(
            '-a', '--enable-all-checks', dest='enable_all_checks', action='store_true',
            help='Enable all error reporting.')
        self.argparser.add_argument(
            '--omit-error-rows', dest='omit_error_rows', action='store_true',
            help='Omit data rows that contain errors, from standard output.')
        self.argparser.add_argument(
            '--label', dest='label',
            help='Add a "label" column to standard error. Useful in automated workflows. '
                 'Use "-" to default to the input filename.')
        self.argparser.add_argument(
            '--header-normalize-space', dest='header_normalize_space', action='store_true',
            help='Strip leading and trailing whitespace and replace sequences of whitespace characters by a single '
                 'space in the header.')
        self.argparser.add_argument(
            '--join-short-rows', dest='join_short_rows', action='store_true',
            help='Merges short rows into a single row.')
        self.argparser.add_argument(
            '--separator', dest='separator', default='\n',
            help='The string with which to join short rows. Defaults to a newline.')
        self.argparser.add_argument(
            '--fill-short-rows', dest='fill_short_rows', action='store_true',
            help='Fill short rows with the missing cells.')
        self.argparser.add_argument(
            '--fillvalue', dest='fillvalue',
            help='The value with which to fill short rows. Defaults to none.')
        # Data quality and repair arguments
        self.argparser.add_argument(
            '--quality-score', dest='quality_score', action='store_true',
            help='Generate a data quality score report.')
        self.argparser.add_argument(
            '--repair', dest='repair', action='store_true',
            help='Automatically repair data quality issues.')
        self.argparser.add_argument(
            '--repair-config', dest='repair_config',
            help='Path to JSON file with repair configuration.')
        self.argparser.add_argument(
            '--field-weights', dest='field_weights',
            help='Path to JSON file with field importance weights.')
        self.argparser.add_argument(
            '--repair-report', dest='repair_report', action='store_true',
            help='Generate a repair report showing all changes made.')

    def main(self):
        if self.additional_input_expected():
            sys.stderr.write('No input file or piped data provided. Waiting for standard input:\n')

        # Check if any options are enabled
        basic_checks_fixes = (
            # Checks
            self.args.length_mismatch or self.args.empty_columns or self.args.enable_all_checks or
            # Fixes
            self.args.header_normalize_space or self.args.join_short_rows or self.args.fill_short_rows
        )
        quality_options = self.args.quality_score or self.args.repair
        
        if not basic_checks_fixes and not quality_options:
            self.argparser.error('No checks, fixes, or quality options were enabled. See available options with: csvclean --help')

        if self.args.join_short_rows and self.args.fill_short_rows:
            self.argparser.error('The --join-short-rows and --fill-short-rows options are mutually exclusive.')

        default = self.args.enable_all_checks

        # Read the original CSV
        df = pd.read_csv(self.skip_lines(), **self.reader_kwargs)
        original_df = df.copy()
        
        # Apply quality scoring
        if self.args.quality_score:
            scorer = QualityScorer()
            quality_report = scorer.generate_quality_report(df)
            print(json.dumps(quality_report, indent=2))
            
        # Apply repairs
        if self.args.repair:
            repairer = DataRepairer()
            
            # Load repair configuration
            column_configs = {}
            if self.args.repair_config:
                with open(self.args.repair_config, 'r') as f:
                    column_configs = json.load(f)
            
            # Load field weights
            repair_options = {}
            if self.args.field_weights:
                with open(self.args.field_weights, 'r') as f:
                    repair_options['field_weights'] = json.load(f)
            
            # Apply repairs
            df, repair_history = repairer.repair(df, column_configs, repair_options)
            
            # Generate repair report
            if self.args.repair_report:
                repair_report = repairer.generate_repair_report()
                print(json.dumps(repair_report, indent=2))
        
        # Write output
        if not (self.args.quality_score and not self.args.repair):
            df.to_csv(self.output_file, index=False, **self.writer_kwargs)
        
        # Continue with original csvclean checks if enabled
        if basic_checks_fixes:
            # Rewind the input file for the original checker
            if self.input_file != sys.stdin:
                self.input_file.seek(0)
            
            reader = agate.csv.reader(self.skip_lines(), **self.reader_kwargs)

            checker = RowChecker(
                reader,
                # Checks
                length_mismatch=default or self.args.length_mismatch,
                empty_columns=default or self.args.empty_columns,
                # Fixes
                header_normalize_space=self.args.header_normalize_space,
                join_short_rows=self.args.join_short_rows,
                separator=self.args.separator,
                fill_short_rows=self.args.fill_short_rows,
                fillvalue=self.args.fillvalue,
                # Other
                zero_based=self.args.zero_based,
                omit_error_rows=self.args.omit_error_rows,
            )

            label = self.args.label
            if label == '-':
                if self.input_file == sys.stdin:
                    label = 'stdin'
                else:
                    label = self.input_file.name

            if checker.errors:
                error_writer = agate.csv.writer(self.error_file, **self.writer_kwargs)

                fieldnames = ['line_number', 'msg'] + checker.column_names
                if self.args.label:
                    fieldnames.insert(0, 'label')
                error_writer.writerow(fieldnames)

                for error in checker.errors:
                    row = [error.line_number, error.msg] + error.row
                    if self.args.label:
                        row.insert(0, label)
                    error_writer.writerow(row)

                sys.exit(1)


def launch_new_instance():
    utility = CSVClean()
    utility.run()


if __name__ == '__main__':
    launch_new_instance()
