from datetime import datetime, timezone
from pathlib import Path
from string import Template
from html import escape
import math
import calendar


def number(value):
    try:
        n = float(value)
        return n if math.isfinite(n) else None
    except (TypeError, ValueError):
        return None


def build_history(raw):
    matrix = raw['sli']
    ids = list(map(str, matrix['serviceids']))
    periods = matrix['periods']
    values = matrix['sli']
    if len(set(ids)) != len(ids) or len(periods) != len(values):
        raise ValueError('Invalid SLI matrix')
    inventory = {str(s['serviceid']): s for s in raw['services']}
    if set(ids) - set(inventory):
        raise ValueError('Unexpected service IDs')
    result = []
    for sid, service in inventory.items():
        tags = {t['tag'].upper(): t['value'] for t in service.get('tags', [])}
        result.append(dict(serviceid=sid, name=service['name'],
                           customer=tags.get('CUSTOMER') or tags.get('ENVIRONMENT') or 'Unknown',
                           component=tags.get('COMPONENT', 'Unknown'),
                           created_at=number(service.get('created_at')), periods={}))
    by_id = {s['serviceid']: s for s in result}
    # Monthly boundaries may be offset from UTC; the midpoint identifies the month.
    for p, row in zip(periods, values):
        if len(row) != len(ids):
            raise ValueError('Invalid SLI row length')
        start, end = int(p['period_from']), int(p['period_to'])
        if end <= start or not 27*86400 <= end-start <= 32*86400:
            raise ValueError('Expected monthly SLA periods')
        ref = datetime.fromtimestamp((start+end)/2, timezone.utc).strftime('%Y-%m')
        for sid, cell in zip(ids, row):
            if ref in by_id[sid]['periods']:
                raise ValueError('Duplicate monthly period')
            u, d, sli = (number(cell.get(k)) for k in ('uptime','downtime','sli'))
            valid = all(v is not None for v in (u,d,sli)) and u >= 0 and d >= 0 and u+d > 0 and 0 <= sli <= 100
            by_id[sid]['periods'][ref] = dict(start=start,end=end,valid=valid,uptime=u,downtime=d,sli=sli)
    return result


class AnnualReport:
    def __init__(self, template_path=None):
        self.path = Path(template_path) if template_path else Path(__file__).resolve().parent.parent / 'templates/email/sla_annual_report.html'

    def build(self, raw, year=None):
        if raw.get('collection_status') != 'success':
            raise ValueError('SLI collection failed or missing status')
        collected = datetime.fromisoformat(raw['collected_at'].replace('Z','+00:00'))
        now = collected.timestamp()
        year = int(year or collected.year)
        if year > collected.year:
            raise ValueError('Future reporting year')
        slo = number(raw['sla']['slo'])
        effective = number(raw['sla']['effective_date'])
        if slo is None or not 0 <= slo <= 100 or effective is None:
            raise ValueError('Invalid SLA configuration')
        services = build_history(raw)
        refs = ['%04d-%02d' % (year,m) for m in range(1,13)]
        # UTC midpoint is used only for month labels; native bounds determine eligibility when available.
        bounds = {}
        for p in raw['sli']['periods']:
            a,b = int(p['period_from']),int(p['period_to'])
            bounds[datetime.fromtimestamp((a+b)/2,timezone.utc).strftime('%Y-%m')] = (a,b)
        def cell(ref, service):
            month = int(ref[-2:])
            a,b = bounds.get(ref,(datetime(year,month,1,tzinfo=timezone.utc).timestamp(),datetime(year,month,calendar.monthrange(year,month)[1],23,59,59,tzinfo=timezone.utc).timestamp()+1))
            if a >= now or b <= max(effective,service['created_at'] or effective):
                return '—', '#64748b', None, False
            p = service['periods'].get(ref)
            if not p or not p['valid']:
                return 'N/A','#b58900',None,True
            return ('%.2f%%' % p['sli']) + ('*' if b>now else ''), '#22a06b' if p['sli']>=slo else '#ef4444',p,False
        def td(text,color=None):
            return '<td style="padding:6px;border-bottom:1px solid #dce3ea;'+('color:'+color+';' if color else '')+'">'+escape(str(text))+'</td>'
        rows=[]; total_u=total_d=0; months=set(); missing=0
        for s in sorted(services,key=lambda x:(x['customer'],x['component'],x['name'])):
            u=d=0; gaps=0; violations=0
            cells=[td(s[k]) for k in ('customer','name','component')]
            for ref in refs:
                label,color,p,gap=cell(ref,s); gaps+=int(gap)
                cells.append(td(label,color))
                if p:
                    u+=p['uptime']; d+=p['downtime']; months.add(ref); violations+=int(p['sli']<slo)
            total_u+=u; total_d+=d; missing+=gaps
            ytd=100*u/(u+d) if u+d else None
            cells.extend([td('N/A' if ytd is None else '%.2f%%'%ytd, '#64748b' if ytd is None else '#b58900' if gaps else '#22a06b' if ytd>=slo else '#ef4444'),td(violations),td(gaps)])
            rows.append('<tr>'+''.join(cells)+'</tr>')
        expected=raw.get('coverage',{}).get('expected_services')
        incomplete=missing>0 or expected!=len(services) or not services or raw.get('coverage',{}).get('coverage_status')=='warning'
        return Template(self.path.read_text(encoding='utf-8')).substitute(environment=escape(str(raw.get('environment_id','Unknown'))),year=year,slo='%.2f%%'%slo,months=len(months),services=len(services),accumulated='%.2f%%'%(100*total_u/(total_u+total_d)) if total_u+total_d else 'N/A',downtime=int(total_d),status='Incomplete coverage — review missing data' if incomplete else 'Available measured periods only',rows='\n'.join(rows),collected=escape(raw['collected_at']))
