#!/usr/bin/env python
import os.path
import sys

import agate
import agatesql  # noqa: F401
from sqlalchemy import create_engine, dialects

from csvkit.cli import CSVKitUtility, isatty, parse_list

try:
    import importlib_metadata
except ImportError:
    import importlib.metadata as importlib_metadata

DIALECTS = dialects.__all__ + tuple(e.name for e in importlib_metadata.entry_points(group='sqlalchemy.dialects'))


class CSVSQL(CSVKitUtility):
    description = 'Generate SQL statements for one or more CSV files, or execute those statements directly on a ' \
                  'database, and execute one or more SQL queries.'
    # Override 'f' because the utility accepts multiple files.
    override_flags = ['f']

    def add_arguments(self):
        self.argparser.add_argument(
            metavar='FILE', nargs='*', dest='input_paths', default=['-'],
            help='The CSV file(s) to operate on. If omitted, will accept input as piped data via STDIN.')
        self.argparser.add_argument(
            '-i', '--dialect', dest='dialect', choices=DIALECTS,
            help='Dialect of SQL to generate. Cannot be used with --db.')
        self.argparser.add_argument(
            '--db', dest='connection_string',
            help='If present, a SQLAlchemy connection string to use to directly execute generated SQL on a database.')
        self.argparser.add_argument(
            '--engine-option', dest='engine_option', nargs=2, action='append', default=[],
            help="A keyword argument to SQLAlchemy's create_engine(), as a space-separated pair. "
                 "This option can be specified multiple times. For example: thick_mode True")
        self.argparser.add_argument(
            '--query', dest='queries', action='append',
            help='Execute one or more SQL queries delimited by --sql-delimiter, and output the result of the last '
                 'query as CSV. QUERY may be a filename. --query may be specified multiple times.')
        self.argparser.add_argument(
            '--insert', dest='insert', action='store_true',
            help='Insert the data into the table. Requires --db.')
        self.argparser.add_argument(
            '--prefix', action='append', default=[],
            help='Add an expression following the INSERT keyword, like OR IGNORE or OR REPLACE.')
        self.argparser.add_argument(
            '--before-insert', dest='before_insert',
            help='Before the INSERT command, execute one or more SQL queries delimited by --sql-delimiter. '
                 'Requires --insert.')
        self.argparser.add_argument(
            '--after-insert', dest='after_insert',
            help='After the INSERT command, execute one or more SQL queries delimited by --sql-delimiter. '
                 'Requires --insert.')
        self.argparser.add_argument(
            '--sql-delimiter', dest='sql_delimiter', default=';',
            help='Delimiter separating SQL queries in --query, --before-insert, and --after-insert.')
        self.argparser.add_argument(
            '--tables', dest='table_names',
            help='A comma-separated list of names of tables to be created. By default, the tables will be named after '
                 'the filenames without extensions or "stdin".')
        self.argparser.add_argument(
            '--no-constraints', dest='no_constraints', action='store_true',
            help='Generate a schema without length limits or null checks. Useful when sampling big tables.')
        self.argparser.add_argument(
            '--unique-constraint', dest='unique_constraint',
            help='A column-separated list of names of columns to include in a UNIQUE constraint.')
        self.argparser.add_argument(
            '--no-create', dest='no_create', action='store_true',
            help='Skip creating the table. Requires --insert.')
        self.argparser.add_argument(
            '--create-if-not-exists', dest='create_if_not_exists', action='store_true',
            help='Create the table if it does not exist, otherwise keep going. Requires --insert.')
        self.argparser.add_argument(
            '--overwrite', dest='overwrite', action='store_true',
            help='Drop the table if it already exists. Requires --insert. Cannot be used with --no-create.')
        self.argparser.add_argument(
            '--db-schema', dest='db_schema',
            help='Optional name of database schema to create table(s) in.')
        self.argparser.add_argument(
            '-y', '--snifflimit', dest='sniff_limit', type=int, default=1024,
            help='Limit CSV dialect sniffing to the specified number of bytes. '
                 'Specify "0" to disable sniffing entirely, or "-1" to sniff the entire file.')
        self.argparser.add_argument(
            '-I', '--no-inference', dest='no_inference', action='store_true',
            help='Disable type inference (and --locale, --date-format, --datetime-format, --no-leading-zeroes) '
                 'when parsing the input.')
        self.argparser.add_argument(
            '--chunk-size', dest='chunk_size', type=int,
            help='Chunk size for batch insert into the table. Requires --insert.')
        self.argparser.add_argument(
            '--min-col-len', dest='min_col_len', type=int, default=1,
            help='The minimum length of text columns.')
        self.argparser.add_argument(
            '--col-len-multiplier', dest='col_len_multiplier', type=int, default=1,
            help='Multiply the maximum column length by this multiplier to accomodate larger values in later runs.')

    def main(self):
        if isatty(sys.stdin) and self.args.input_paths == ['-']:
            self.argparser.error('You must provide an input file or piped data.')

        self.input_files = []
        self.connection = None
        self.table_names = []
        self.unique_constraint = []

        if self.args.table_names:
            self.table_names = self.args.table_names.split(',')
        if self.args.unique_constraint:
            self.unique_constraint = self.args.unique_constraint.split(',')

        # Create a SQLite database in memory if no connection string is specified
        if self.args.queries and not self.args.connection_string:
            self.args.connection_string = "sqlite:///:memory:"
            self.args.insert = True

        if self.args.dialect and self.args.connection_string:
            self.argparser.error('The --dialect option is only valid when neither --db nor --query are specified.')
        if self.args.insert and not self.args.connection_string:
            self.argparser.error('The --insert option is only valid when either --db or --query is specified.')

        if self.args.no_create and not self.args.insert:
            self.argparser.error('The --no-create option is only valid if --insert is also specified.')
        if self.args.create_if_not_exists and not self.args.insert:
            self.argparser.error('The --create-if-not-exists option is only valid if --insert is also specified.')
        if self.args.overwrite and not self.args.insert:
            self.argparser.error('The --overwrite option is only valid if --insert is also specified.')
        if self.args.overwrite and self.args.no_create:
            self.argparser.error('The --overwrite option is only valid if --no-create is not specified.')
        if self.args.before_insert and not self.args.insert:
            self.argparser.error('The --before-insert option is only valid if --insert is also specified.')
        if self.args.after_insert and not self.args.insert:
            self.argparser.error('The --after-insert option is only valid if --insert is also specified.')
        if self.args.chunk_size and not self.args.insert:
            self.argparser.error('The --chunk-size option is only valid if --insert is also specified.')

        if self.args.no_create and self.args.create_if_not_exists:
            self.argparser.error('The --no-create and --create-if-not-exists options are mutually exclusive.')

        # Lazy open files
        for path in self.args.input_paths:
            self.input_files.append(self._open_input_file(path))

        # Establish database validity before reading CSV files
        if self.args.connection_string:
            try:
                engine = create_engine(self.args.connection_string, **parse_list(self.args.engine_option))
            except ImportError as e:
                raise ImportError(
                    "You don't appear to have the necessary database backend installed for connection string you're "
                    "trying to use. Available backends include:\n\nPostgreSQL:\tpip install psycopg2\nMySQL:\t\tpip "
                    "install mysql-connector-python OR pip install mysqlclient\n\nFor details on connection strings "
                    "and other backends, please see the SQLAlchemy documentation on dialects at:\n\n"
                    "https://www.sqlalchemy.org/docs/dialects/"
                ) from e
            except Exception as e:
                # Handle database connection failures
                error_msg = str(e)
                if 'could not connect' in error_msg.lower() or 'connection refused' in error_msg.lower():
                    raise ConnectionError(
                        f"Failed to connect to the database: {error_msg}\n\n"
                        "Possible solutions:\n"
                        "1. Check if the database server is running\n"
                        "2. Verify the host, port, username, and password in the connection string\n"
                        "3. Ensure the database exists\n"
                        "4. Check network connectivity to the database server"
                    ) from e
                elif 'access denied' in error_msg.lower() or 'permission denied' in error_msg.lower():
                    raise PermissionError(
                        f"Access denied to the database: {error_msg}\n\n"
                        "Possible solutions:\n"
                        "1. Verify the username and password in the connection string\n"
                        "2. Ensure the user has the necessary permissions (e.g., CREATE TABLE, INSERT)\n"
                        "3. Check if the database requires SSL/TLS connection"
                    ) from e
                else:
                    raise ConnectionError(
                        f"Failed to connect to the database: {error_msg}\n\n"
                        "For more information, check the SQLAlchemy documentation or your database server logs."
                    ) from e

            try:
                self.connection = engine.connect()
            except Exception as e:
                raise ConnectionError(
                    f"Failed to establish a database connection: {str(e)}"
                ) from e

        try:
            self._failsafe_main()
        finally:
            for f in self.input_files:
                f.close()

            if self.connection:
                self.connection.close()
                engine.dispose()

    def _failsafe_main(self):
        """
        Inner main function. If anything fails in here, file handles and
        database connections will be safely closed.
        """
        if self.connection:
            transaction = self.connection.begin()

        for f in self.input_files:
            try:
                # Try to use name specified via --tables
                table_name = self.table_names.pop(0)
            except IndexError:
                if f == sys.stdin:
                    table_name = "stdin"
                else:
                    # Use filename as table name
                    table_name = os.path.splitext(os.path.basename(f.name))[0]

            table = None
            sniff_limit = self.args.sniff_limit if self.args.sniff_limit != -1 else None

            try:
                table = agate.Table.from_csv(
                    f,
                    skip_lines=self.args.skip_lines,
                    sniff_limit=sniff_limit,
                    column_types=self.get_column_types(),
                    **self.reader_kwargs,
                )
            except StopIteration:
                # Catch cases where no table data was provided and fall through
                # to query logic
                continue

            if table:
                if self.connection:
                    if self.args.before_insert:
                        for query in self.args.before_insert.split(self.args.sql_delimiter):
                            if query.strip():
                                try:
                                    self.connection.exec_driver_sql(query)
                                except Exception as e:
                                    error_msg = str(e)
                                    if 'syntax error' in error_msg.lower() or 'sqlstate' in error_msg.lower():
                                        raise SQLError(
                                            f"SQL syntax error in before-insert query: {error_msg}\n\n"
                                            f"Problematic query: {query}\n\n"
                                            "Possible solutions:\n"
                                            "1. Check the SQL syntax for errors\n"
                                            "2. Verify table and column names exist\n"
                                            "3. Ensure the query is compatible with your database dialect"
                                        ) from e
                                    else:
                                        raise SQLError(
                                            f"Failed to execute before-insert query: {error_msg}\n\n"
                                            f"Problematic query: {query}"
                                        ) from e

                    try:
                        table.to_sql(
                            self.connection,
                            table_name,
                            overwrite=self.args.overwrite,
                            create=not self.args.no_create,
                            create_if_not_exists=self.args.create_if_not_exists,
                            insert=self.args.insert and len(table.rows) > 0,
                            prefixes=self.args.prefix,
                            db_schema=self.args.db_schema,
                            constraints=not self.args.no_constraints,
                            unique_constraint=self.unique_constraint,
                            chunk_size=self.args.chunk_size,
                            min_col_len=self.args.min_col_len,
                            col_len_multiplier=self.args.col_len_multiplier,
                        )
                    except Exception as e:
                        error_msg = str(e)
                        if 'table already exists' in error_msg.lower():
                            raise SQLError(
                                f"Table '{table_name}' already exists in the database.\n\n"
                                "Possible solutions:\n"
                                "1. Use --overwrite to drop the existing table and create a new one\n"
                                "2. Use --create-if-not-exists to skip creating the table if it already exists\n"
                                "3. Specify a different table name using --tables"
                            ) from e
                        elif 'column' in error_msg.lower() and ('does not exist' in error_msg.lower() or 'ambiguous' in error_msg.lower()):
                            raise SQLError(
                                f"Column error when processing table '{table_name}': {error_msg}\n\n"
                                "Possible solutions:\n"
                                "1. Verify column names in the CSV file match the expected names\n"
                                "2. Check for duplicate column names\n"
                                "3. Ensure the table schema matches the CSV data structure"
                            ) from e
                        elif 'data type' in error_msg.lower() or 'type mismatch' in error_msg.lower() or 'cannot cast' in error_msg.lower():
                            raise DataError(
                                f"Data type mismatch when processing table '{table_name}': {error_msg}\n\n"
                                "Possible solutions:\n"
                                "1. Check if the CSV data matches the expected data types\n"
                                "2. Use --no-inference to disable type inference and treat all data as strings\n"
                                "3. Specify custom column types using --types\n"
                                "4. Clean the data to remove invalid values"
                            ) from e
                        elif 'permission denied' in error_msg.lower() or 'access denied' in error_msg.lower():
                            raise PermissionError(
                                f"Permission denied when processing table '{table_name}': {error_msg}\n\n"
                                "Possible solutions:\n"
                                "1. Ensure the database user has the necessary permissions (CREATE, INSERT, UPDATE, DELETE)\n"
                                "2. Check if the user has access to the specified database schema\n"
                                "3. Verify the table ownership and permissions"
                            ) from e
                        else:
                            raise SQLError(
                                f"Failed to process table '{table_name}': {error_msg}\n\n"
                                "For more information, check the SQLAlchemy documentation or your database server logs."
                            ) from e

                    if self.args.after_insert:
                        for query in self.args.after_insert.split(self.args.sql_delimiter):
                            if query.strip():
                                try:
                                    self.connection.exec_driver_sql(query)
                                except Exception as e:
                                    error_msg = str(e)
                                    if 'syntax error' in error_msg.lower() or 'sqlstate' in error_msg.lower():
                                        raise SQLError(
                                            f"SQL syntax error in after-insert query: {error_msg}\n\n"
                                            f"Problematic query: {query}\n\n"
                                            "Possible solutions:\n"
                                            "1. Check the SQL syntax for errors\n"
                                            "2. Verify table and column names exist\n"
                                            "3. Ensure the query is compatible with your database dialect"
                                        ) from e
                                    else:
                                        raise SQLError(
                                            f"Failed to execute after-insert query: {error_msg}\n\n"
                                            f"Problematic query: {query}"
                                        ) from e

                # Output SQL statements
                else:
                    statement = table.to_sql_create_statement(
                        table_name,
                        dialect=self.args.dialect,
                        db_schema=self.args.db_schema,
                        constraints=not self.args.no_constraints,
                        unique_constraint=self.unique_constraint,
                    )

                    self.output_file.write(f'{statement}\n')

        if self.connection:
            if self.args.queries:
                queries = []
                for query in self.args.queries:
                    if os.path.exists(query):
                        try:
                            with open(query) as f:
                                query = f.read()
                        except Exception as e:
                            raise FileError(
                                f"Failed to read query file '{query}': {str(e)}\n\n"
                                "Possible solutions:\n"
                                "1. Check if the file exists and is readable\n"
                                "2. Verify the file path is correct\n"
                                "3. Ensure you have permission to read the file"
                            ) from e
                    queries += query.split(self.args.sql_delimiter)

                # Execute the specified SQL queries.
                rows = None

                for query in queries:
                    if query.strip():
                        try:
                            rows = self.connection.exec_driver_sql(query)
                        except Exception as e:
                            error_msg = str(e)
                            if 'syntax error' in error_msg.lower() or 'sqlstate' in error_msg.lower():
                                raise SQLError(
                                    f"SQL syntax error in query: {error_msg}\n\n"
                                    f"Problematic query: {query}\n\n"
                                    "Possible solutions:\n"
                                    "1. Check the SQL syntax for errors\n"
                                    "2. Verify table and column names exist\n"
                                    "3. Ensure the query is compatible with your database dialect"
                                ) from e
                            elif 'table' in error_msg.lower() and ('does not exist' in error_msg.lower() or 'ambiguous' in error_msg.lower()):
                                raise SQLError(
                                    f"Table error in query: {error_msg}\n\n"
                                    f"Problematic query: {query}\n\n"
                                    "Possible solutions:\n"
                                    "1. Verify the table name exists in the database\n"
                                    "2. Check if the table is in the correct database schema\n"
                                    "3. Ensure you have permission to access the table"
                                ) from e
                            elif 'column' in error_msg.lower() and ('does not exist' in error_msg.lower() or 'ambiguous' in error_msg.lower()):
                                raise SQLError(
                                    f"Column error in query: {error_msg}\n\n"
                                    f"Problematic query: {query}\n\n"
                                    "Possible solutions:\n"
                                    "1. Verify column names exist in the specified table(s)\n"
                                    "2. Check for duplicate column names in JOIN operations\n"
                                    "3. Ensure column aliases are correctly used"
                                ) from e
                            elif 'permission denied' in error_msg.lower() or 'access denied' in error_msg.lower():
                                raise PermissionError(
                                    f"Permission denied when executing query: {error_msg}\n\n"
                                    f"Problematic query: {query}\n\n"
                                    "Possible solutions:\n"
                                    "1. Ensure the database user has the necessary permissions (SELECT, INSERT, UPDATE, DELETE, etc.)\n"
                                    "2. Check if the user has access to the specified database schema\n"
                                    "3. Verify table and column permissions"
                                ) from e
                            else:
                                raise SQLError(
                                    f"Failed to execute query: {error_msg}\n\n"
                                    f"Problematic query: {query}\n\n"
                                    "For more information, check the SQLAlchemy documentation or your database server logs."
                                ) from e

                # Output the result of the last query as CSV
                if rows and rows.returns_rows:
                    try:
                        output = agate.csv.writer(self.output_file, **self.writer_kwargs)
                        output.writerow(rows._metadata.keys)
                        for row in rows:
                            output.writerow(row)
                    except Exception as e:
                        raise DataError(
                            f"Failed to write query results to CSV: {str(e)}\n\n"
                            "Possible solutions:\n"
                            "1. Check if the output file is writable\n"
                            "2. Verify there is enough disk space\n"
                            "3. Ensure the query results do not contain unsupported data types"
                        ) from e

            transaction.commit()


def launch_new_instance():
    utility = CSVSQL()
    utility.run()


if __name__ == '__main__':
    launch_new_instance()
