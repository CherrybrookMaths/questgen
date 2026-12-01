"""Standard 2 papers filed as course 'unknown' at stage 0 (their names say "Standard Maths", "Std", "HSC Std", "S2": the stage-0
course rule did not know these spellings, so they were excluded as off-course and never got a course). Moved into Standard.
# owner 1 Dec: "Also can u run a drive rescan? We have a suspcisiouly low amount of standard batches", then "we can do some reclassification now"
Not moved: the 12 "Copy of 2024 ... S2 - Trial" files and WME 2023 (copies of papers already held: same size or same school and year).
Run with QG_DB set; idempotent."""
import os, sqlite3
IDS = [10, 135, 133, 130, 517, 14, 13, 11, 18, 19, 9, 92, 127]
db = sqlite3.connect(os.environ['QG_DB'])
n = db.execute(f"update documents set course='standard' where course='unknown' and id in ({','.join(map(str, IDS))})").rowcount
db.commit(); print(f'reclass std_1201: {n} documents moved to standard')
