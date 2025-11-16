#!/usr/bin/env python
import itertools
import sys

import agate
import pandas as pd

from csvkit.cli import QUOTING_CHOICES, CSVKitUtility, make_default_headers
from csvkit.extensions.type_inference import TypeInferrer, FormatOptimizer


class CSVFormat(CSVKitUtility):
    description = 'Convert a CSV file to a custom output format.'
    override_flags = ['I']

    def add_arguments(self):
        self.argparser.add_argument(
            '-E', '--skip-header', dest='skip_header', action='store_true',
            help='Do not output a header row.')
        self.argparser.add_argument(
            '-D', '--out-delimiter', dest='out_delimiter',
            help='Delimiting character of the output file.')
        self.argparser.add_argument(
            '-T', '--out-tabs', dest='out_tabs', action='store_true',
            help='Specify that the output file is delimited with tabs. Overrides "-D".')
        self.argparser.add_argument(
            '-A', '--out-asv', dest='out_asv', action='store_true',
            help='Specify that the output file is delimited with the ASCII unit separator and record separator. '
                 'Overrides "-T", "-D" and "-M".')
        self.argparser.add_argument(
            '-Q', '--out-quotechar', dest='out_quotechar',
            help='Character used to quote strings in the output file.')
        self.argparser.add_argument(
            '-U', '--out-quoting', dest='out_quoting', type=int, choices=QUOTING_CHOICES,
            help='Quoting style used in the output file: 0 quote minimal, 1 quote all, '
                 '2 quote non-numeric, 3 quote none.')
        self.argparser.add_argument(
            '-B', '--out-no-doublequote', dest='out_doublequote', action='store_false',
            help='Whether or not double quotes are doubled in the output file.')
        self.argparser.add_argument(
            '-P', '--out-escapechar', dest='out_escapechar',
            help='Character used to escape the delimiter in the output file if --quoting 3 ("Quote None") is '
                 'specified and to escape the QUOTECHAR if --out-no-doublequote is specified.')
        self.argparser.add_argument(
            '-M', '--out-lineterminator', dest='out_lineterminator',
            help='Character used to terminate lines in the output file.')
        # Smart type inference and formatting options
        self.argparser.add_argument(
            '--smart', dest='smart_format', action='store_true',
            help='Enable smart type inference and automatic formatting optimization.')
        self.argparser.add_argument(
            '--custom-types', dest='custom_types_file',
            help='Path to a JSON file containing custom type definitions.')
        self.argparser.add_argument(
            '--confidence-threshold', dest='confidence_threshold', type=float, default=0.5,
            help='Minimum confidence threshold for type inference (default: 0.5).')

    def _extract_csv_writer_kwargs(self):
        kwargs = {}

        if self.args.line_numbers:
            kwargs['line_numbers'] = True

        if self.args.out_asv:
            kwargs['delimiter'] = '\x1f'
        elif self.args.out_tabs:
            kwargs['delimiter'] = '\t'
        elif self.args.out_delimiter:
            kwargs['delimiter'] = self.args.out_delimiter

        if self.args.out_asv:
            kwargs['lineterminator'] = '\x1e'
        elif self.args.out_lineterminator:
            kwargs['lineterminator'] = self.args.out_lineterminator

        for arg in ('quotechar', 'quoting', 'doublequote', 'escapechar'):
            value = getattr(self.args, f'out_{arg}')
            if value is not None:
                kwargs[arg] = value

        return kwargs

    def main(self):
        if self.additional_input_expected():
            sys.stderr.write('No input file or piped data provided. Waiting for standard input:\n')

        # Smart formatting logic
        if self.args.smart_format:
            # Use pandas to read CSV for better type handling
            df = pd.read_csv(
                self.input_file,
                skiprows=self.args.skip_lines,
                header=None if self.args.no_header_row else 'infer',
                **self.reader_kwargs
            )
            
            # Add default headers if no header row
            if self.args.no_header_row:
                df.columns = make_default_headers(len(df.columns))
            
            # Initialize type inferrer
            inferrer = TypeInferrer(self.args.custom_types_file)
            
            # Infer column types
            column_types = inferrer.infer_types(df)
            
            # Filter types by confidence threshold
            filtered_types = {}
            for col_name, (type_name, confidence) in column_types.items():
                if confidence >= self.args.confidence_threshold:
                    filtered_types[col_name] = type_name
                else:
                    filtered_types[col_name] = 'text'
            
            # Initialize format optimizer and apply formatting
            optimizer = FormatOptimizer()
            formatted_df = optimizer.optimize_dataframe(df, filtered_types)
            
            # Write the formatted result
            formatted_df.to_csv(
                self.output_file,
                sep=self.writer_kwargs.get('delimiter', ','),
                quotechar=self.writer_kwargs.get('quotechar', '"'),
                quoting=self.writer_kwargs.get('quoting', 0),
                doublequote=self.writer_kwargs.get('doublequote', True),
                escapechar=self.writer_kwargs.get('escapechar', None),
                lineterminator=self.writer_kwargs.get('lineterminator', '\n'),
                header=not self.args.skip_header,
                index=False
            )
        # Original formatting logic
        else:
            writer = agate.csv.writer(self.output_file, **self.writer_kwargs)

            if self.args.out_quoting == 2:
                table = agate.Table.from_csv(
                    self.input_file,
                    skip_lines=self.args.skip_lines,
                    column_types=self.get_column_types(),
                    **self.reader_kwargs,
                )

                # table.to_csv() has no option to omit the column names.
                if not self.args.skip_header:
                    writer.writerow(table.column_names)

                writer.writerows(table.rows)
            else:
                reader = agate.csv.reader(self.skip_lines(), **self.reader_kwargs)
                if self.args.no_header_row:
                    # Peek at a row to get the number of columns.
                    _row = next(reader)
                    headers = make_default_headers(len(_row))
                    reader = itertools.chain([headers, _row], reader)

                if self.args.skip_header:
                    next(reader)

                writer.writerows(reader)


def launch_new_instance():
    utility = CSVFormat()
    utility.run()


if __name__ == '__main__':
    launch_new_instance()
