# Fieldwork practice

Use the local Yople folder from the downloaded archive. Each group in `fieldwork/inputs.json` contains a fictional discrepancy, a corrected control and a condition that stops work. Read one group at a time. Record the result you expect and the person who should review it.

Run `python3 -B check_fieldwork.py --show` to compute all results without opening the keys. Run `python3 -B check_fieldwork.py` to compare against `answers/fieldwork.json`. Keep the accompanying `check_practice.py` in the same folder. No other packages or network access are needed. The examples support Python 3.10 or newer.

A match describes only the supplied records. The photo example compares fictional metadata. The castle sketch describes a story setting. Jira proposals stay on paper. Do not use personal data, submit decisions, connect an account or make live changes. Notes, links and scope are in the [fieldwork guide](https://github.com/sipyourdrink-ltd/yople/blob/main/docs/fieldwork.md).
