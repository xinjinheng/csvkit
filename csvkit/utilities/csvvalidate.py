#!/usr/bin/env python

import sys
import json
import re
from typing import Dict, List, Optional, Any

import agate
from agate.data_types import Text, Number, Boolean, Date, DateTime

from csvkit.cli import CSVKitUtility


class CSVValidate(CSVKitUtility):
    description = 'Validate and clean CSV files with configurable rules.'
    override_flags = ['L', 'I']

    def add_arguments(self):
        # Common arguments
        self.argparser.add_argument(
            '--config', dest='config_file',
            help='Path to JSON configuration file with validation rules.')
        self.argparser.add_argument(
            '--repair', dest='repair', action='store_true',
            help='Enable automatic repair mode (default: only validate).')
        self.argparser.add_argument(
            '--report', dest='report_path',
            help='Path to output validation report (format: CSV or JSON based on extension).')
        self.argparser.add_argument(
            '--strict', dest='strict', action='store_true',
            help='Strict mode: stop immediately on first validation error.')
        self.argparser.add_argument(
            '--exclude-columns', dest='exclude_columns',
            help='Comma-separated list of columns to exclude from validation.')
        
        # Quick rule arguments
        self.argparser.add_argument(
            '--max-length', dest='max_length', action='append',
            help='Maximum length for a column (format: "100:name").')
        self.argparser.add_argument(
            '--min-length', dest='min_length', action='append',
            help='Minimum length for a column (format: "10:name").')
        self.argparser.add_argument(
            '--data-type', dest='data_type', action='append',
            help='Data type for a column (format: "number:age").')
        self.argparser.add_argument(
            '--required', dest='required', action='append',
            help='Mark column as required (format: "name").')
        self.argparser.add_argument(
            '--pattern', dest='pattern', action='append',
            help='Regex pattern for a column (format: "^\d{3}$:phone").')
        self.argparser.add_argument(
            '--allowed-values', dest='allowed_values', action='append',
            help='Allowed values for a column (format: "active,inactive:status").')

    def main(self):
        if self.additional_input_expected():
            sys.stderr.write('No input file or piped data provided. Waiting for standard input:\n')

        # Parse exclude columns
        exclude_columns = set()
        if self.args.exclude_columns:
            exclude_columns = set(col.strip() for col in self.args.exclude_columns.split(','))

        # Load configuration
        config = {}
        if self.args.config_file:
            with open(self.args.config_file, 'r') as f:
                config = json.load(f)

        # Parse quick rules
        quick_rules = {}
        if self.args.max_length:
            for rule in self.args.max_length:
                length, col = rule.split(':', 1)
                col = col.strip()
                if col not in quick_rules:
                    quick_rules[col] = {}
                quick_rules[col]['max_length'] = int(length.strip())
        if self.args.min_length:
            for rule in self.args.min_length:
                length, col = rule.split(':', 1)
                col = col.strip()
                if col not in quick_rules:
                    quick_rules[col] = {}
                quick_rules[col]['min_length'] = int(length.strip())
        if self.args.data_type:
            for rule in self.args.data_type:
                data_type, col = rule.split(':', 1)
                col = col.strip()
                if col not in quick_rules:
                    quick_rules[col] = {}
                quick_rules[col]['data_type'] = data_type.strip()
        if self.args.required:
            for col in self.args.required:
                col = col.strip()
                if col not in quick_rules:
                    quick_rules[col] = {}
                quick_rules[col]['required'] = True
        if self.args.pattern:
            for rule in self.args.pattern:
                pattern, col = rule.split(':', 1)
                col = col.strip()
                if col not in quick_rules:
                    quick_rules[col] = {}
                quick_rules[col]['pattern'] = pattern.strip()
        if self.args.allowed_values:
            for rule in self.args.allowed_values:
                values_str, col = rule.split(':', 1)
                col = col.strip()
                if col not in quick_rules:
                    quick_rules[col] = {}
                quick_rules[col]['allowed_values'] = [v.strip() for v in values_str.split(',')]

        # Merge rules: command-line > config > default
        rules = config.get('rules', {})
        # Apply quick rules on top of config rules
        for col, col_rules in quick_rules.items():
            if col not in rules:
                rules[col] = {}
            rules[col].update(col_rules)

        # Determine data types for columns
        data_types = []
        reader = agate.csv.reader(self.skip_lines(), **self.reader_kwargs)
        header = next(reader)

        for col in header:
            if col in exclude_columns:
                data_types.append(Text())
                continue
            
            # Get data type from rules or default to Text
            col_rules = rules.get(col, {})
            type_name = col_rules.get('data_type', 'text')
            
            if type_name.lower() == 'number':
                data_types.append(Number())
            elif type_name.lower() == 'boolean':
                data_types.append(Boolean())
            elif type_name.lower() == 'date':
                data_types.append(Date())
            elif type_name.lower() == 'datetime':
                data_types.append(DateTime())
            else:
                data_types.append(Text())

        # Create agate table for validation
        table = agate.Table.from_csv(self.input_file, column_types=data_types, header=True)

        # Validate each row
        errors = []
        cleaned_rows = [header]
        
        for row_num, row in enumerate(table.rows, start=2):  # 2 because header is row 1
            row_errors = []
            cleaned_row = list(row)
            
            for col_idx, col_name in enumerate(header):
                if col_name in exclude_columns:
                    continue
                
                value = row[col_idx]
                col_rules = rules.get(col_name, {})
                
                # Validate required field
                if col_rules.get('required') and (value is None or str(value).strip() == ''):
                    row_errors.append({
                        'line_number': row_num,
                        'column_name': col_name,
                        'value': value,
                        'error_type': 'required_field_missing',
                        'description': col_rules.get('required_message', 'Required field missing.')
                    })
                
                # Validate data type
                data_type = table.column_types[col_idx]
                try:
                    data_type.cast(value)
                except Exception as e:
                    row_errors.append({
                        'line_number': row_num,
                        'column_name': col_name,
                        'value': value,
                        'error_type': 'data_type_mismatch',
                        'description': col_rules.get('data_type_message', f'Invalid data type. Expected {data_type.__class__.__name__}. {str(e)}')
                    })
                    
                    if self.args.repair:
                        # Attempt to repair data type
                        if isinstance(data_type, Number):
                            # Remove non-numeric characters except for . and -
                            cleaned_value = re.sub(r'[^\d.-]', '', str(value))
                            try:
                                cleaned_row[col_idx] = data_type.cast(cleaned_value)
                            except:
                                pass  # If repair fails, leave as original
                        elif isinstance(data_type, Date):
                            # Try to parse date with common formats
                            try:
                                from dateutil import parser
                                parsed_date = parser.parse(str(value), fuzzy=True)
                                cleaned_row[col_idx] = parsed_date.strftime('%Y-%m-%d')
                            except ImportError:
                                # dateutil not installed, try with strptime
                                import datetime
                                date_formats = ['%Y-%m-%d', '%m/%d/%Y', '%d/%m/%Y', '%b %d %Y', '%B %d %Y', '%Y/%m/%d']
                                for fmt in date_formats:
                                    try:
                                        parsed_date = datetime.datetime.strptime(str(value), fmt)
                                        cleaned_row[col_idx] = parsed_date.strftime('%Y-%m-%d')
                                        break
                                    except:
                                        continue
                            except:
                                pass  # If repair fails, leave as original
                    
                # Validate max length
                if col_rules.get('max_length') and value is not None:
                    max_length = col_rules['max_length']
                    if len(str(value)) > max_length:
                        row_errors.append({
                            'line_number': row_num,
                            'column_name': col_name,
                            'value': value,
                            'error_type': 'max_length_exceeded',
                            'description': col_rules.get('max_length_message', f'Value exceeds maximum length of {max_length}.')
                        })
                        
                        if self.args.repair:
                            cleaned_row[col_idx] = str(value)[:max_length]
                    
                # Validate min length
                if col_rules.get('min_length') and value is not None:
                    min_length = col_rules['min_length']
                    if len(str(value)) < min_length:
                        row_errors.append({
                            'line_number': row_num,
                            'column_name': col_name,
                            'value': value,
                            'error_type': 'min_length_not_met',
                            'description': col_rules.get('min_length_message', f'Value does not meet minimum length of {min_length}.')
                        })
                        
                        if self.args.repair:
                            # Pad with spaces or 0s depending on data type
                            if isinstance(data_type, Number):
                                cleaned_row[col_idx] = str(value).zfill(min_length)
                            else:
                                cleaned_row[col_idx] = str(value).ljust(min_length)
                
                # Validate regex pattern
                if col_rules.get('pattern') and value is not None:
                    pattern = col_rules['pattern']
                    if not re.match(pattern, str(value)):
                        row_errors.append({
                            'line_number': row_num,
                            'column_name': col_name,
                            'value': value,
                            'error_type': 'pattern_mismatch',
                            'description': col_rules.get('pattern_message', f'Value does not match pattern: {pattern}')
                        })
                
                # Validate allowed values
                if col_rules.get('allowed_values') and value is not None:
                    allowed_values = [str(v) for v in col_rules['allowed_values']]
                    if str(value) not in allowed_values:
                        row_errors.append({
                            'line_number': row_num,
                            'column_name': col_name,
                            'value': value,
                            'error_type': 'invalid_value',
                            'description': col_rules.get('allowed_values_message', f'Value not in allowed list: {", ".join(allowed_values)}')
                        })
            
            # Check for strict mode
            if self.args.strict and row_errors:
                errors.extend(row_errors)
                break
            
            # Add errors to list
            if row_errors:
                errors.extend(row_errors)
            
            # Add cleaned row to output
            cleaned_rows.append(cleaned_row)
        
        # Write cleaned data to stdout
        output_writer = agate.csv.writer(self.output_file, **self.writer_kwargs)
        for row in cleaned_rows:
            output_writer.writerow(row)
        
        # Generate report
        if self.args.report_path or errors:
            report = {
                'total_rows': len(table.rows),
                'total_errors': len(errors),
                'error_types': {},
                'errors': errors
            }
            
            # Calculate error type distribution
            for error in errors:
                error_type = error['error_type']
                report['error_types'][error_type] = report['error_types'].get(error_type, 0) + 1
            
            # Write report to file or stderr
            report_file = None
            try:
                if self.args.report_path:
                    report_file = open(self.args.report_path, 'w')
                else:
                    report_file = sys.stderr
                
                if self.args.report_path and self.args.report_path.endswith('.json'):
                    json.dump(report, report_file, indent=2, default=str)
                else:
                    # Write as CSV
                    report_writer = agate.csv.writer(report_file)
                    report_writer.writerow(['line_number', 'column_name', 'value', 'error_type', 'description'])
                    for error in errors:
                        report_writer.writerow([
                            error['line_number'],
                            error['column_name'],
                            error['value'],
                            error['error_type'],
                            error['description']
                        ])
            finally:
                if report_file and report_file != sys.stderr:
                    report_file.close()
            
        # Exit with error code if there are errors
        if errors:
            sys.exit(1)


def launch_new_instance():
    utility = CSVValidate()
    utility.run()


if __name__ == '__main__':
    launch_new_instance()