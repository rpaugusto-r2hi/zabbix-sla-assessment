import argparse
import json
import sys
from contextlib import redirect_stdout
from modules.sla_standardization import SLAStandardization


def main():
    parser = argparse.ArgumentParser(description='SLA Standardization - read-only')
    parser.add_argument('--group', default='MONITORING')
    parser.add_argument('--input', help='Offline readiness JSON; no API calls')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        with redirect_stdout(sys.stderr):
            if args.input:
                with open(args.input, encoding='utf-8-sig') as f:
                    result = SLAStandardization().plan(json.load(f))
            else:
                from modules.config import Config
                from modules.zabbix_api import ZabbixAPI
                from modules.sla_readiness import SLAReadiness
                api = ZabbixAPI(Config())
                try:
                    api.validate_version()
                    result = SLAStandardization(api).plan(SLAReadiness(api).assess(args.group))
                finally:
                    api.close()
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=True))
        else:
            print('ZABBIX SLA STANDARDIZATION | DRY-RUN')
            print('Group:', result['group'])
            for key, value in result['summary'].items():
                print('{}: {}'.format(key, value))
            print('\nTEMPLATE IMPACT')
            for entry in result['template_impact']:
                impact = entry['impact']
                print('Source {} | Candidates {} | Root {} | Hosts {} | Outside {} | {}'.format(
                    entry['source_triggerid'], len(entry['candidates']), impact.get('root_triggerid', '-'),
                    impact.get('affected_hosts', '-'), impact.get('outside_candidates', '-'), impact['status']))
            print('\nPROPOSED ACTIONS')
            for action in result['actions']:
                print('{} | {} | {}'.format(action['hostname'], action['action'], action.get('sla_type', 'HOST')))
            print('\nNo changes were applied.')
        return 0
    except Exception as exc:
        print('ERROR: {}'.format(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
