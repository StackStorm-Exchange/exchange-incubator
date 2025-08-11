#!/usr/bin/env python3

import os
import uuid
import cx_Oracle
import pandas as pd
from openpyxl.utils import get_column_letter
from openpyxl.styles import Font
from st2common.runners.base_action import Action
import requests

class QueryOracleExport(Action):
    def run(self, user, password, host, port, service, sql, slack_token, slack_channel):
        dsn = cx_Oracle.makedsn(host, port, service_name=service)
        conn = cx_Oracle.connect(user, password, dsn=dsn)
        cursor = conn.cursor()
        cursor.execute(sql)
        cols = [desc[0] for desc in cursor.description]
        rows = cursor.fetchall()
        conn.close()

        # Create DataFrame manually (no warning)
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
                return f"❌ Slack upload failed: {response.text}"
        finally:
            try:
                os.remove(filepath)
            except Exception as e:
                return f"✅ Upload OK, cleanup failed: {str(e)}"

        return "✅ File uploaded to Slack and cleaned up."
