import csv


def parse_row(line):
    return next(csv.reader([line]))
