#!/usr/bin/env python3

import pymysql
from tabulate import tabulate
from st2common.runners.base_action import Action

class QueryMariaDB(Action):
    def run(self, user, password, host, port, database, sql):
        # Try host, then fallback
        fallback_hosts = [host, "172.20.10.3"] if host != "172.20.10.3" else [host]

        conn = None
        error_messages = []
        connected_host = None

        for h in fallback_hosts:
            try:
                conn = pymysql.connect(
                    host=h,
                    user=user,
                    password=password,
                    database=database,
                    port=port
                )
                connected_host = h  # capture the successful one
                break
            except Exception as e:
                error_messages.append(f"{h}: {e}")

        if conn is None:
            all_errors = "\n".join(error_messages)
            raise Exception(f"❌ Failed to connect to all MariaDB hosts:\n{all_errors}")

        # Run SQL
        cursor = conn.cursor()
        cursor.execute(sql)
        cols = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        table = tabulate(rows, headers=cols, tablefmt="github")
        return table
