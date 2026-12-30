from collections import Counter, defaultdict
from modules.sla_provisioning import SLAProvisioning


class SLAReadiness(SLAProvisioning):
    COMPONENT_PATHS = {
        'ZABBIX/SERVER': 'SERVER', 'ZABBIX/DATABASE': 'DATABASE',
        'ZABBIX/FRONTEND': 'FRONTEND', 'ZABBIX/PROXY': 'PROXY',
        'GRAFANA': 'GRAFANA', 'ZABBIX/GRAFANA': 'GRAFANA'
    }
    ENVIRONMENT_TAGS = ('ENVIRONMENT', 'company', 'CUSTOMER', 'Customer')
    AGENT_KEYS = ('agent.ping', 'zabbix[host,agent,available]',
                  'zabbix[host,active_agent,available]')

    def get_readiness_hosts(self, groupids):
        return self.api.call('host.get', {
            'output': ['hostid', 'host', 'name', 'status'],
            'groupids': groupids, 'selectTags': 'extend',
            'selectGroups': ['groupid', 'name'],
            'selectParentTemplates': ['templateid', 'host', 'name'],
            'sortfield': 'host'})

    @classmethod
    def matches_key(cls, key, kind):
        if kind == 'ICMP':
            return key == 'icmpping' or key.startswith('icmpping[')
        return key in cls.AGENT_KEYS

    def get_availability_triggers(self, hostids):
        result = defaultdict(list)
        if not hostids:
            return result
        for start in range(0, len(hostids), 100):
            triggers = self.api.call('trigger.get', {
                'output': ['triggerid', 'description', 'expression',
                           'recovery_expression', 'recovery_mode', 'status',
                           'priority', 'templateid'],
                'hostids': hostids[start:start+100], 'selectTags': 'extend',
                'selectHosts': ['hostid', 'host'],
                'selectItems': ['itemid', 'hostid', 'key_', 'status', 'type', 'delay'],
                'selectFunctions': 'extend',
                'selectDependencies': ['triggerid', 'description', 'status']})
            for trigger in triggers:
                if not any(self.matches_key(i.get('key_', ''), k)
                           for i in trigger.get('items', []) for k in ('ICMP', 'AGENT')):
                    continue
                for host in trigger.get('hosts', []):
                    bucket = result[host['hostid']]
                    if not any(t['triggerid'] == trigger['triggerid'] for t in bucket):
                        bucket.append(trigger)
        return result

    def classify_component(self, groups, root):
        matches = [(g['name'], component) for g in groups
                   for path, component in self.COMPONENT_PATHS.items()
                   if g['name'] == root+'/'+path or g['name'].startswith(root+'/'+path+'/')]
        return {c for _, c in matches}, sorted({g for g, _ in matches})

    def classify_environment(self, tags, groups, root):
        sources = {k: sorted(tags[k]) for k in self.ENVIRONMENT_TAGS if k in tags}
        prefix = root + '/ZABBIX/PROXY/'
        values = {g['name'][len(prefix):].split('/')[0] for g in groups
                  if g['name'].startswith(prefix) and g['name'][len(prefix):]}
        if values:
            sources['host_group'] = sorted(values)
        if not sources:
            return None, None, sources, ['ENVIRONMENT_TAG_MISSING']
        if any(len(v) != 1 for v in sources.values()):
            return None, None, sources, ['ENVIRONMENT_SOURCE_CONFLICT']
        if any(not v[0].strip() for v in sources.values()):
            return None, None, sources, ['ENVIRONMENT_SOURCE_EMPTY']
        if len({v[0].strip().upper() for v in sources.values()}) != 1:
            return None, None, sources, ['ENVIRONMENT_CLASSIFICATION_CONFLICT']
        source = next(iter(sources))
        return sources[source][0].strip().upper(), source, sources, []

    @staticmethod
    def compare_host_tags(tags, expected):
        changes, conflicts = [], []
        for key, value in expected.items():
            if value is None:
                continue
            current = tags.get(key, set())
            if not current:
                changes.append({'tag': key, 'value': value, 'action': 'ADD'})
            elif current != {value}:
                conflicts.append({'tag': key, 'current': sorted(current), 'expected': value})
        return changes, conflicts

    def inspect_check(self, host, trigger, kind):
        tags = self.get_tags(trigger)
        changes, conflicts = self.compare_host_tags(tags, {
            'SLA_HOST': '{HOST.HOST}', 'SLA_TYPE': kind})
        items = []
        for item in trigger.get('items', []):
            if item.get('hostid') != host['hostid'] or not self.matches_key(item.get('key_', ''), kind):
                continue
            item_type = str(item.get('type'))
            items.append(dict(item, key=item['key_'], enabled=str(item['status']) == '0',
                              collection_mode={'0': 'PASSIVE_AGENT', '7': 'ACTIVE_AGENT',
                                               '5': 'ZABBIX_INTERNAL'}.get(item_type, 'OTHER')))
        enabled = str(trigger['status']) == '0'
        single = {h['hostid'] for h in trigger.get('hosts', [])} == {host['hostid']}
        available = enabled and single and any(i['enabled'] for i in items)
        compatible = available and tags.get('SLA_TYPE') == {kind} and tags.get('SLA_HOST') in (
            {'{HOST.HOST}'}, {host['host']})
        return {'triggerid': trigger['triggerid'], 'name': trigger['description'],
                'expression': trigger.get('expression'), 'recovery_expression': trigger.get('recovery_expression'),
                'recovery_mode': trigger.get('recovery_mode'), 'enabled': enabled, 'single_host': single,
                'available': available, 'templateid': trigger.get('templateid'),
                'inherited': str(trigger.get('templateid') or '0') != '0',
                'items': items, 'enabled_icmp_items': [i for i in items if i['enabled']] if kind == 'ICMP' else [],
                'all_items': trigger.get('items', []), 'functions': trigger.get('functions', []),
                'dependencies': trigger.get('dependencies', []), 'tags': trigger.get('tags', []),
                'required_tags': changes, 'tag_conflicts': conflicts,
                'expression_review_required': True, 'existing_sla_compatible': compatible}

    def assess_agent(self, host, triggers):
        inspected = [self.inspect_check(host, t, 'AGENT') for t in triggers
                     if any(self.matches_key(i.get('key_', ''), 'AGENT') for i in t.get('items', []))]
        available = [t for t in inspected if t['available']]
        compatible = [t for t in available if t['existing_sla_compatible']]
        if not inspected:
            status = 'AGENT_TRIGGER_NOT_FOUND'
        elif not available:
            status = 'AGENT_TRIGGER_UNAVAILABLE'
        elif len(available) > 1:
            status = 'MULTIPLE_AGENT_TRIGGERS'
        elif not compatible:
            status = 'AGENT_TRIGGER_REVIEW_REQUIRED'
        else:
            status = 'AGENT_EXPRESSION_REVIEW_REQUIRED'
        return {'status': status, 'triggers_found': len(inspected),
                'available_triggers': len(available), 'compatible_triggers': len(compatible), 'triggers': inspected}

    def inspect_host(self, host, triggers, root):
        tags = self.get_tags(host)
        groups = host.get('groups', host.get('hostgroups', []))
        components, matched = self.classify_component(groups, root)
        result = {'hostid': host['hostid'], 'hostname': host['host'], 'visible_name': host['name'],
                  'platform': None, 'component': None, 'environment': None, 'environment_source': None,
                  'environment_sources': {}, 'status': None, 'reasons': [],
                  'groups': [g['name'] for g in groups], 'matched_groups': matched,
                  'templates': host.get('parentTemplates', []),
                  'host_tags': {k: sorted(v) for k, v in sorted(tags.items())},
                  'required_host_tags': [], 'host_tag_conflicts': [], 'icmp_triggers': [],
                  'agent': {'status': 'NOT_APPLICABLE', 'triggers_found': 0, 'available_triggers': 0,
                            'compatible_triggers': 0, 'triggers': []}}
        if str(host['status']) != '0':
            result['status'] = 'HOST_DISABLED'
            return result
        if not components:
            result['status'] = 'OUT_OF_SCOPE'
            return result
        result['agent'] = self.assess_agent(host, triggers)
        if len(components) != 1:
            result['status'] = 'CLASSIFICATION_CONFLICT'
            result['reasons'] = ['MULTIPLE_COMPONENT_GROUPS']
            return result
        component = next(iter(components))
        environment, source, sources, reasons = self.classify_environment(tags, groups, root)
        changes, conflicts = self.compare_host_tags(tags, {'PLATFORM': 'ZABBIX', 'COMPONENT': component,
                                                          'ENVIRONMENT': environment})
        inspected = [self.inspect_check(host, t, 'ICMP') for t in triggers
                     if any(self.matches_key(i.get('key_', ''), 'ICMP') for i in t.get('items', []))]
        available = [t for t in inspected if t['available']]
        compatible = [t for t in available if t['existing_sla_compatible']]
        result.update(platform='ZABBIX', component=component, environment=environment,
                      environment_source=source, environment_sources=sources, reasons=list(reasons),
                      required_host_tags=changes, host_tag_conflicts=conflicts, icmp_triggers=inspected)
        if reasons or conflicts:
            result['reasons'].append('CLASSIFICATION_REVIEW_REQUIRED')
        if changes:
            result['reasons'].append('HOST_TAGS_REQUIRED')
        if not available:
            result['reasons'].append('ICMP_NOT_FOUND')
        elif len(compatible) > 1:
            result['reasons'].append('MULTIPLE_SLA_TRIGGERS')
        elif not compatible:
            result['reasons'].append('ICMP_TRIGGER_REVIEW_REQUIRED')
        result['status'] = ('CLASSIFICATION_CONFLICT' if reasons or conflicts else
                            'ICMP_NOT_FOUND' if not available else
                            'TRIGGER_REVIEW_REQUIRED' if len(compatible) != 1 else
                            'HOST_TAGS_REQUIRED' if changes else 'READY')
        return result

    def assess(self, group_name='MONITORING'):
        groups = self.get_groups(group_name)
        hosts = self.get_readiness_hosts([g['groupid'] for g in groups])
        triggers = self.get_availability_triggers([h['hostid'] for h in hosts if str(h['status']) == '0'])
        results = [self.inspect_host(h, triggers.get(h['hostid'], []), group_name) for h in hosts]
        potential = [h for h in results if h['status'] not in ('OUT_OF_SCOPE', 'HOST_DISABLED')]
        statuses = Counter(h['status'] for h in results)
        agent_checks = [t for h in potential for t in h['agent']['triggers']]
        return {'mode': 'readiness', 'group': group_name, 'summary': {
            'groups': len(groups), 'total_hosts': len(hosts), 'potential_hosts': len(potential),
            'ready_hosts': statuses['READY'], 'pending_hosts': len(potential)-statuses['READY'],
            'out_of_scope': statuses['OUT_OF_SCOPE'], 'disabled_hosts': statuses['HOST_DISABLED'],
            'components': dict(sorted(Counter(h['component'] for h in results if h['component']).items())),
            'statuses': dict(sorted(statuses.items()))}, 'agent_summary': {
            'potential_hosts': len(potential),
            'hosts_with_agent_trigger': sum(h['agent']['triggers_found'] > 0 for h in potential),
            'hosts_with_available_trigger': sum(h['agent']['available_triggers'] > 0 for h in potential),
            'total_triggers': len(agent_checks),
            'statuses': dict(sorted(Counter(h['agent']['status'] for h in potential).items())),
            'item_keys': dict(sorted(Counter(i['key'] for t in agent_checks for i in t['items']).items())),
            'trigger_sources': dict(sorted(Counter(str(t['templateid']) for t in agent_checks if t['inherited']).items()))},
            'hosts': results}
