"""Read-only SLA standardization and trigger inheritance assessment."""
from collections import Counter, defaultdict


class SLAStandardization:
    def __init__(self, api=None):
        self.api = api

    def get_triggers(self, ids):
        return self.api.call('trigger.get', {
            'triggerids': list(ids),
            'output': ['triggerid', 'templateid', 'description', 'status'],
            'selectHosts': ['hostid', 'host', 'status'],
            'selectTags': 'extend'})

    def impact(self, source, scope):
        if self.api is None:
            return {'status': 'OFFLINE_NOT_VERIFIED'}
        chain, seen = [], set()
        current = source
        while current != '0':
            if current in seen:
                raise ValueError('Trigger inheritance cycle: ' + current)
            seen.add(current)
            rows = self.get_triggers([current])
            if len(rows) != 1:
                return {'status': 'SOURCE_NOT_VISIBLE', 'chain': chain}
            row = rows[0]
            chain.append(row)
            current = str(row['templateid'])
        root = chain[-1]['triggerid']
        # templateids is not a parent-trigger filter. Use filter on templateid.
        frontier, visited, hosts = [root], {root}, {}
        while frontier:
            following = []
            for start in range(0, len(frontier), 100):
                rows = self.api.call('trigger.get', {
                    'filter': {'templateid': frontier[start:start+100]},
                    'output': ['triggerid', 'templateid'],
                    'selectHosts': ['hostid', 'host', 'status']})
                for row in rows:
                    tid = row['triggerid']
                    if tid in visited:
                        continue
                    visited.add(tid)
                    following.append(tid)
                    for host in row.get('hosts', []):
                        if str(host.get('status')) in ('0', '1'):
                            hosts[host['hostid']] = host
            frontier = following
        return {'status': 'VISIBLE_SCOPE_ONLY', 'root_triggerid': root,
                'chain': chain, 'descendant_triggers': len(visited)-1,
                'affected_hosts': len(hosts),
                'outside_candidates': len(set(hosts)-scope),
                'hosts': sorted(hosts.values(), key=lambda h: h['host'])}

    def plan(self, readiness):
        candidates = [h for h in readiness['hosts'] if h['status'] not in
                      ('OUT_OF_SCOPE', 'HOST_DISABLED')]
        scope = {h['hostid'] for h in candidates}
        actions, sources = [], defaultdict(list)
        for host in candidates:
            name = host['hostname']
            def add(action, **details):
                actions.append(dict(action=action, hostname=name, hostid=host['hostid'], **details))
            if host.get('host_tag_conflicts') or not host.get('environment'):
                add('REVIEW_CLASSIFICATION', sources=host.get('environment_sources', {}))
            if host.get('required_host_tags'):
                add('PROPOSE_HOST_TAGS', tags=host['required_host_tags'])
            for kind, triggers in [('ICMP', host['icmp_triggers']), ('AGENT', host['agent']['triggers'])]:
                available = [t for t in triggers if t['available']]
                if len(available) != 1:
                    add('REVIEW_TRIGGER_SELECTION', sla_type=kind, available=len(available), found=len(triggers))
                for t in triggers:
                    source = str(t.get('templateid') or '0')
                    if source != '0':
                        sources[source].append(dict(hostid=host['hostid'], hostname=name, sla_type=kind, triggerid=t['triggerid']))
                    if t.get('dependencies'):
                        add('REVIEW_DEPENDENCIES', sla_type=kind, triggerid=t['triggerid'], dependencies=t['dependencies'])
                    if t.get('required_tags') or t.get('tag_conflicts'):
                        add('REVIEW_TRIGGER_TAGS', sla_type=kind, triggerid=t['triggerid'], source=source,
                            tags=t.get('required_tags', []), conflicts=t.get('tag_conflicts', []))
        impacts = []
        for source, refs in sorted(sources.items()):
            impacts.append(dict(source_triggerid=source, candidates=refs, impact=self.impact(source, scope)))
        return dict(mode='DRY_RUN', group=readiness['group'], api_writes=False,
                    summary=dict(candidate_hosts=len(scope), actions=len(actions),
                                 source_triggers=len(impacts), action_counts=dict(Counter(a['action'] for a in actions))),
                    actions=actions, template_impact=impacts)
