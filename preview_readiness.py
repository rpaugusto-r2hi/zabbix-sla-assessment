import argparse
import json
import sys
from contextlib import redirect_stdout

from modules.config import Config
from modules.zabbix_api import ZabbixAPI
from modules.sla_readiness import SLAReadiness


def print_readiness(result):
    print('\nZABBIX SLA READINESS\n' + '=' * 80)
    print('Mode: READ-ONLY | Group: ' + result['group'])
    for title, key in [('ICMP READINESS', 'summary'), ('AGENT READINESS', 'agent_summary')]:
        print('\n' + title + '\n' + '-' * 80)
        for name, value in result[key].items():
            if isinstance(value, dict):
                print('\n' + name.upper())
                for k, v in value.items():
                    print('  {:<48} {}'.format(k, v))
            else:
                print('{:<40} {}'.format(name, value))
    print('\nHOST CLASSIFICATION\n' + '-' * 80)
    for host in result['hosts']:
        print('{:<25} {:<12} {:<18} {}'.format(host['hostname'], host['component'] or '-',
                                                host['environment'] or '-', host['status']))
        for tag in host['required_host_tags']:
            print('  + {}={}'.format(tag['tag'], tag['value']))
        agent = host['agent']
        if agent['status'] != 'NOT_APPLICABLE':
            print('  AGENT: ' + agent['status'])
            for trigger in agent['triggers']:
                print('    Trigger: {} | Source: {} | Enabled: {}'.format(
                    trigger['triggerid'], trigger['templateid'], trigger['enabled']))
                print('    Expression: {}'.format(trigger['expression']))
                for item in trigger['items']:
                    print('    Item: {} | {}'.format(item['key'], item['collection_mode']))
                for dep in trigger['dependencies']:
                    print('    Dependency: {} {}'.format(dep['triggerid'], dep.get('description', '')))
    print('\nNo changes were applied.')


def main():
    parser = argparse.ArgumentParser(description='Zabbix SLA Readiness Assessment')
    parser.add_argument('--group', default='MONITORING')
    parser.add_argument('--json', action='store_true')
    args = parser.parse_args()
    try:
        with redirect_stdout(sys.stderr):
            api = ZabbixAPI(Config())
            try:
                api.validate_version()
                result = SLAReadiness(api).assess(args.group)
            finally:
                api.close()
        if args.json:
            print(json.dumps(result, indent=2, ensure_ascii=True))
        else:
            print_readiness(result)
        return 0
    except Exception as exc:
        print('ERROR: {}'.format(exc), file=sys.stderr)
        return 1


if __name__ == '__main__':
    sys.exit(main())
