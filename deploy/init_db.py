"""Provision the isolated database and Django login used by the Compose demo."""

from contextlib import closing
from os import environ

import pyodbc


def odbc_value(value):
    return "{" + value.replace("}", "}}") + "}"


def main():
    # Keep the privileged password in the bootstrap container only.
    admin_password = odbc_value(environ["MSSQL_SA_PASSWORD"])
    app_password = environ["MOC_DB_PASSWORD"].replace("'", "''")
    connection_string = (
        "DRIVER={ODBC Driver 18 for SQL Server};SERVER=db,1433;DATABASE=master;"
        f"UID=sa;PWD={admin_password};Encrypt=yes;TrustServerCertificate=yes;"
    )
    with closing(pyodbc.connect(connection_string, autocommit=True, timeout=10)) as connection:
        cursor = connection.cursor()
        if cursor.execute("SELECT DB_ID(N'MocFashion_Group')").fetchone()[0] is None:
            cursor.execute("CREATE DATABASE [MocFashion_Group]")
        if cursor.execute("SELECT SUSER_ID(N'moc_app')").fetchone()[0] is None:
            cursor.execute(f"CREATE LOGIN [moc_app] WITH PASSWORD = N'{app_password}'")
        cursor.execute("USE [MocFashion_Group]")
        if cursor.execute("SELECT USER_ID(N'moc_app')").fetchone()[0] is None:
            cursor.execute("CREATE USER [moc_app] FOR LOGIN [moc_app]")
        if cursor.execute("SELECT IS_ROLEMEMBER(N'db_owner', N'moc_app')").fetchone()[0] != 1:
            cursor.execute("ALTER ROLE [db_owner] ADD MEMBER [moc_app]")


if __name__ == "__main__":
    main()
