#!/usr/bin/env python

import json
import sys
from collections import OrderedDict

import agate

from csvkit.cli import CSVKitUtility, default_str_decimal, match_column_identifier


class CSVJSON(CSVKitUtility):
    description = 'Convert a CSV file into JSON (or GeoJSON).'

    def add_arguments(self):
        self.argparser.add_argument(
            '-i', '--indent', dest='indent', type=int,
            help='Indent the output JSON this many spaces. Disabled by default.')
        self.argparser.add_argument(
            '-k', '--key', dest='key',
            help='Output JSON as an object keyed by a given column, KEY, rather than as an array. All column values '
                 'must be unique. If --lat and --lon are specified, this column is used as the GeoJSON Feature ID.')
        self.argparser.add_argument(
            '--lat', dest='lat',
            help='A column index or name containing a latitude. Output will be GeoJSON instead of JSON. '
                 'Requires --lon.')
        self.argparser.add_argument(
            '--lon', dest='lon',
            help='A column index or name containing a longitude. Output will be GeoJSON instead of JSON. '
                 'Requires --lat.')
        self.argparser.add_argument(
            '--type', dest='type',
            help='A column index or name containing a GeoJSON type. Output will be GeoJSON instead of JSON. '
                 'Requires --lat and --lon.')
        self.argparser.add_argument(
            '--geometry', dest='geometry',
            help='A column index or name containing a GeoJSON geometry. Output will be GeoJSON instead of JSON. '
                 'Requires --lat and --lon.')
        self.argparser.add_argument(
            '--crs', dest='crs',
            help='A coordinate reference system string to be included with GeoJSON output. Requires --lat and --lon.')
        self.argparser.add_argument(
            '--no-bbox', dest='no_bbox', action='store_true',
            help='Disable the calculation of a bounding box.')
        self.argparser.add_argument(
            '--stream', dest='streamOutput', action='store_true',
            help='Output JSON as a stream of newline-separated objects, rather than an as an array.')
        self.argparser.add_argument(
            '-y', '--snifflimit', dest='sniff_limit', type=int, default=1024,
            help='Limit CSV dialect sniffing to the specified number of bytes. '
                 'Specify "0" to disable sniffing entirely, or "-1" to sniff the entire file.')
        self.argparser.add_argument(
            '-I', '--no-inference', dest='no_inference', action='store_true',
            help='Disable type inference (and --locale, --date-format, --datetime-format, --no-leading-zeroes) '
                 'when parsing the input.')

    def main(self):
        """
        Convert CSV to JSON.
        """
        if self.args.lat and not self.args.lon:
            self.argparser.error('--lon is required whenever --lat is specified.')
        if self.args.lon and not self.args.lat:
            self.argparser.error('--lat is required whenever --lon is specified.')

        if self.args.crs and not self.args.lat:
            self.argparser.error('--crs is only allowed when --lat and --lon are also specified.')
        if self.args.type and not self.args.lat:
            self.argparser.error('--type is only allowed when --lat and --lon are also specified.')
        if self.args.geometry and not self.args.lat:
            self.argparser.error('--geometry is only allowed when --lat and --lon are also specified.')

        if self.args.key and self.args.streamOutput and not (self.args.lat and self.args.lon):
            self.argparser.error('--key is only allowed with --stream when --lat and --lon are also specified.')

        self.json_kwargs = {
            'indent': self.args.indent,
        }

        if self.can_stream():
            if self.additional_input_expected():
                sys.stderr.write('No input file or piped data provided. Waiting for standard input:\n')

            if self.is_geo():
                self.streaming_output_ndgeojson()
            else:
                self.streaming_output_ndjson()

        else:
            if self.additional_input_expected():
                self.argparser.error('You must provide an input file or piped data.')

            if self.is_geo():
                self.output_geojson()
            else:
                self.output_json()

    def dump_json(self, data, newline=False):
        try:
            json.dump(data, self.output_file, default=default_str_decimal, ensure_ascii=False, **self.json_kwargs)
            if newline:
                self.output_file.write("\n")
        except TypeError as e:
            error_msg = str(e)
            if 'not JSON serializable' in error_msg:
                # Extract the problematic type from the error message
                problematic_type = error_msg.split(':')[-1].strip()
                raise DataError(
                    f"Data contains values that are not JSON serializable: {problematic_type}\n\n"
                    "Possible solutions:\n"
                    "1. Use --no-inference to disable type inference and treat all data as strings\n"
                    "2. Clean the data to remove unsupported data types\n"
                    "3. Ensure all date/time values are in a valid format"
                ) from e
            elif 'circular reference detected' in error_msg:
                raise DataError(
                    "Data contains circular references that cannot be serialized to JSON.\n\n"
                    "Possible solutions:\n"
                    "1. Check if your data has self-referencing structures\n"
                    "2. Flatten the data structure to remove circular references\n"
                    "3. Use a custom JSON encoder to handle circular references"
                ) from e
            else:
                raise DataError(
                    f"Failed to serialize data to JSON: {error_msg}\n\n"
                    "Possible solutions:\n"
                    "1. Check if your data contains unsupported data types\n"
                    "2. Use --no-inference to disable type inference\n"
                    "3. Ensure all data values are in a valid format"
                ) from e
        except OverflowError as e:
            raise DataError(
                f"Failed to serialize data to JSON: {str(e)}\n\n"
                "This usually happens when trying to serialize very large numbers.\n\n"
                "Possible solutions:\n"
                "1. Convert large numbers to strings before serialization\n"
                "2. Use a custom JSON encoder that handles large numbers\n"
                "3. Split the data into smaller chunks for processing"
            ) from e
        except Exception as e:
            raise DataError(
                f"Failed to write JSON output: {str(e)}\n\n"
                "Possible solutions:\n"
                "1. Check if the output file is writable\n"
                "2. Verify there is enough disk space\n"
                "3. Ensure the data does not contain invalid characters"
            ) from e

    def can_stream(self):
        return (
            self.args.streamOutput
            and self.args.no_inference
            and self.args.sniff_limit == 0
            and not self.args.skip_lines
        )

    def is_geo(self):
        return self.args.lat and self.args.lon

    def read_csv_to_table(self):
        sniff_limit = self.args.sniff_limit if self.args.sniff_limit != -1 else None
        return agate.Table.from_csv(
            self.input_file,
            skip_lines=self.args.skip_lines,
            sniff_limit=sniff_limit,
            column_types=self.get_column_types(),
            **self.reader_kwargs,
        )

    def output_json(self):
        try:
            table = self.read_csv_to_table()
            table.to_json(
                self.output_file,
                key=self.args.key,
                newline=self.args.streamOutput,
                indent=self.args.indent,
            )
        except Exception as e:
            error_msg = str(e)
            if 'duplicate key' in error_msg.lower():
                raise DataError(
                    f"Failed to output JSON with key '{self.args.key}': {error_msg}\n\n"
                    "When using --key, all values in the specified column must be unique.\n\n"
                    "Possible solutions:\n"
                    "1. Choose a column with unique values\n"
                    "2. Remove duplicate rows from the input CSV\n"
                    "3. Use a different output format that doesn't require unique keys"
                ) from e
            else:
                raise DataError(
                    f"Failed to convert CSV to JSON: {error_msg}\n\n"
                    "Possible solutions:\n"
                    "1. Check if the input CSV is in a valid format\n"
                    "2. Ensure all column names are valid\n"
                    "3. Use --no-inference to disable type inference if you encounter data type issues"
                ) from e

    def output_geojson(self):
        table = self.read_csv_to_table()
        geojson_generator = self.GeoJsonGenerator(self.args, table.column_names)

        if self.args.streamOutput:
            for row in table.rows:
                self.dump_json(geojson_generator.feature_for_row(row), newline=True)
        else:
            self.dump_json(geojson_generator.generate_feature_collection(table))

    def streaming_output_ndjson(self):
        rows = agate.csv.reader(self.input_file, **self.reader_kwargs)
        column_names = next(rows)

        for row in rows:
            data = OrderedDict()
            for i, column in enumerate(column_names):
                try:
                    data[column] = row[i]
                except IndexError:
                    data[column] = None
            self.dump_json(data, newline=True)

    def streaming_output_ndgeojson(self):
        rows = agate.csv.reader(self.input_file, **self.reader_kwargs)
        column_names = next(rows)
        geojson_generator = self.GeoJsonGenerator(self.args, column_names)

        for row in rows:
            self.dump_json(geojson_generator.feature_for_row(row), newline=True)

    class GeoJsonGenerator:
        def __init__(self, args, column_names):
            self.args = args
            self.column_names = column_names

            self.lat_column = match_column_identifier(column_names, self.args.lat, self.args.zero_based)

            self.lon_column = match_column_identifier(column_names, self.args.lon, self.args.zero_based)

            if self.args.type:
                self.type_column = match_column_identifier(column_names, self.args.type, self.args.zero_based)
            else:
                self.type_column = None

            if self.args.geometry:
                self.geometry_column = match_column_identifier(column_names, self.args.geometry, self.args.zero_based)
            else:
                self.geometry_column = None

            if self.args.key:
                self.id_column = match_column_identifier(column_names, self.args.key, self.args.zero_based)
            else:
                self.id_column = None

        def generate_feature_collection(self, table):
            features = []
            bounds = self.GeoJsonBounds()

            for row in table.rows:
                feature = self.feature_for_row(row)

                if not self.args.no_bbox:
                    bounds.add_feature(feature)

                features.append(feature)

            items = [
                ('type', 'FeatureCollection'),
                ('features', features),
            ]

            if not self.args.no_bbox:
                items.insert(1, ('bbox', bounds.bbox()))

            if self.args.crs:
                items.append(('crs', OrderedDict([
                    ('type', 'name'),
                    ('properties', {
                        'name': self.args.crs,
                    }),
                ])))

            return OrderedDict(items)

        def feature_for_row(self, row):
            feature = OrderedDict([
                ('type', 'Feature'),
                ('properties', OrderedDict()),
            ])

            for i, c in enumerate(row):
                # Prevent "type" or geo fields from being added to properties.
                if c is None or i in (self.type_column, self.lat_column, self.lon_column, self.geometry_column):
                    continue
                if i == self.id_column:
                    feature['id'] = c
                elif c:
                    feature['properties'][self.column_names[i]] = c

            feature['geometry'] = self.geometry_for_row(row)

            return feature

        def geometry_for_row(self, row):
            lat = None
            lon = None

            if self.geometry_column is not None:
                try:
                    geometry_data = row[self.geometry_column]
                    if geometry_data is None or geometry_data.strip() == '':
                        return None
                    return json.loads(geometry_data)
                except json.JSONDecodeError as e:
                    raise DataError(
                        f"Invalid GeoJSON geometry in column '{self.column_names[self.geometry_column]}': {str(e)}\n\n"
                        f"Problematic geometry data: {row[self.geometry_column]}\n\n"
                        "Possible solutions:\n"
                        "1. Ensure all geometry data is in valid GeoJSON format\n"
                        "2. Check for missing or malformed JSON structures\n"
                        "3. Remove or fix rows with invalid geometry data"
                    ) from e
                except Exception as e:
                    raise DataError(
                        f"Failed to process geometry data in column '{self.column_names[self.geometry_column]}': {str(e)}\n\n"
                        f"Problematic geometry data: {row[self.geometry_column]}\n\n"
                        "Possible solutions:\n"
                        "1. Ensure all geometry data is in a valid format\n"
                        "2. Check for empty or null values in the geometry column\n"
                        "3. Verify the geometry column contains valid JSON data"
                    ) from e

            if self.lat_column is not None and self.lon_column is not None:
                try:
                    lon_data = row[self.lon_column]
                    lat_data = row[self.lat_column]
                    
                    if lon_data is None or lon_data.strip() == '':
                        lon = None
                    else:
                        lon = float(lon_data)
                        
                    if lat_data is None or lat_data.strip() == '':
                        lat = None
                    else:
                        lat = float(lat_data)
                        
                    # Validate latitude and longitude values
                    if lat is not None and (lat < -90 or lat > 90):
                        raise DataError(
                            f"Invalid latitude value: {lat}\n\n"
                            "Latitude must be between -90 and 90 degrees.\n\n"
                            f"Problematic row: {row}\n\n"
                            "Possible solutions:\n"
                            "1. Fix invalid latitude values in the input CSV\n"
                            "2. Remove rows with invalid geographic coordinates\n"
                            "3. Ensure the latitude column contains valid numeric values"
                        )
                        
                    if lon is not None and (lon < -180 or lon > 180):
                        raise DataError(
                            f"Invalid longitude value: {lon}\n\n"
                            "Longitude must be between -180 and 180 degrees.\n\n"
                            f"Problematic row: {row}\n\n"
                            "Possible solutions:\n"
                            "1. Fix invalid longitude values in the input CSV\n"
                            "2. Remove rows with invalid geographic coordinates\n"
                            "3. Ensure the longitude column contains valid numeric values"
                        )
                        
                except ValueError as e:
                    raise DataError(
                        f"Failed to convert geographic coordinates to numbers: {str(e)}\n\n"
                        f"Problematic latitude data: {row[self.lat_column]}\n"
                        f"Problematic longitude data: {row[self.lon_column]}\n"
                        f"Problematic row: {row}\n\n"
                        "Possible solutions:\n"
                        "1. Ensure latitude and longitude columns contain valid numeric values\n"
                        "2. Remove rows with non-numeric geographic coordinates\n"
                        "3. Check if the latitude and longitude columns are correctly specified"
                    ) from e
                except Exception as e:
                    raise DataError(
                        f"Failed to process geographic coordinates: {str(e)}\n\n"
                        f"Problematic latitude data: {row[self.lat_column]}\n"
                        f"Problematic longitude data: {row[self.lon_column]}\n"
                        f"Problematic row: {row}\n\n"
                        "Possible solutions:\n"
                        "1. Check if the latitude and longitude columns exist\n"
                        "2. Ensure the columns contain valid geographic coordinate data\n"
                        "3. Verify the column indices or names are correctly specified"
                    ) from e

            if lon and lat:
                return OrderedDict([
                    ('type', 'Point'),
                    ('coordinates', [lon, lat]),
                ])

        class GeoJsonBounds:
            def __init__(self):
                self.min_lon = None
                self.min_lat = None
                self.max_lon = None
                self.max_lat = None

            def bbox(self):
                return [self.min_lon, self.min_lat, self.max_lon, self.max_lat]

            def add_feature(self, feature):
                if 'geometry' in feature and 'coordinates' in feature['geometry']:
                    self.update_coordinates(feature['geometry']['coordinates'])

            def update_lat(self, lat):
                if self.min_lat is None or lat < self.min_lat:
                    self.min_lat = lat
                if self.max_lat is None or lat > self.max_lat:
                    self.max_lat = lat

            def update_lon(self, lon):
                if self.min_lon is None or lon < self.min_lon:
                    self.min_lon = lon
                if self.max_lon is None or lon > self.max_lon:
                    self.max_lon = lon

            def update_coordinates(self, coordinates):
                if len(coordinates) <= 3 and isinstance(coordinates[0], (float, int)):
                    self.update_lon(coordinates[0])
                    self.update_lat(coordinates[1])
                else:
                    for coordinate in coordinates:
                        self.update_coordinates(coordinate)


def launch_new_instance():
    utility = CSVJSON()
    utility.run()


if __name__ == '__main__':
    launch_new_instance()
