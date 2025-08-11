#!/usr/bin/env python3

import cx_Oracle
from tabulate import tabulate
from st2common.runners.base_action import Action

class QueryOracle(Action):
    def run(self, user, password, host, port, service, sql):
        dsn = cx_Oracle.makedsn(host, port, service_name=service)
        conn = cx_Oracle.connect(user, password, dsn=dsn)
        cursor = conn.cursor()
        cursor.execute(sql)
        cols = [d[0] for d in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        # Format as a GitHub‑style table for Slack
        table = tabulate(rows, headers=cols, tablefmt="github")
        return table
