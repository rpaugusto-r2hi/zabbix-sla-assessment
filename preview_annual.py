import argparse
import json
from pathlib import Path
from modules.annual_report import AnnualReport

p=argparse.ArgumentParser()
p.add_argument('input')
p.add_argument('--year',type=int)
p.add_argument('--output',default='sla_annual_test.html')
a=p.parse_args()
raw=json.loads(Path(a.input).read_text(encoding='utf-8-sig'))
Path(a.output).write_text(AnnualReport().build(raw,a.year),encoding='utf-8')
print('Report generated:',a.output)
