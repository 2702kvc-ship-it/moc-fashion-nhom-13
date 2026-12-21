#!/usr/bin/env python
"""Django entry point for the SQL Server-backed Mộc Fashion website."""
import os
import sys

if __name__ == '__main__':
    os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings_sqlserver')
    from django.core.management import execute_from_command_line
    execute_from_command_line(sys.argv)
