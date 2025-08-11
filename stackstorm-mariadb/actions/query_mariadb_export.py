#!/usr/bin/env python3

import os
import uuid
import pymysql
import pandas as pd
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font
from st2common.runners.base_action import Action
import requests

class QueryMariaDBExport(Action):
    def run(self, user, password, host, port, database, sql, slack_token, slack_channel):
        conn = pymysql.connect(
            host=host,
            user=user,
            password=password,
            database=database,
            port=port
        )
        cursor = conn.cursor()
        cursor.execute(sql)
        cols = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        # Create DataFrame
        df = pd.DataFrame(rows, columns=cols)

        # Save to Excel
        file_id = str(uuid.uuid4())
        filename = f"query_result_{file_id}.xlsx"
        filepath = f"/tmp/{filename}"
        df.to_excel(filepath, index=False)

        # Excel formatting
        from openpyxl import load_workbook
        wb = load_workbook(filepath)
        ws = wb.active
        for cell in ws[1]:
            cell.font = Font(bold=True)
        for col in ws.columns:
            max_len = max(len(str(cell.value)) if cell.value else 0 for cell in col)
            ws.column_dimensions[get_column_letter(col[0].column)].width = max_len + 2
        wb.save(filepath)

        # Upload to Slack
        try:
            with open(filepath, 'rb') as f:
                response = requests.post(
                    "https://slack.com/api/files.upload",
                    headers={"Authorization": f"Bearer {slack_token}"},
                    data={"channels": slack_channel},
                    files={"file": (filename, f)},
                )
            if not response.ok or not response.json().get("ok"):
                return f"\u274c Slack upload failed: {response.text}"
        finally:
            try:
                os.remove(filepath)
            except Exception as e:
                return f"\u2705 Upload OK, cleanup failed: {str(e)}"

        return "\u2705 File uploaded to Slack and cleaned up."
