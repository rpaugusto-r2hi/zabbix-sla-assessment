# Zabbix SLA Assessment

A lightweight Python-based solution for native Zabbix SLA assessment, infrastructure readiness and configuration standardization planning.

## Overview

Zabbix SLA Assessment provides a foundation for infrastructure availability reporting using native Zabbix Services and SLA capabilities.

The project supports Grafana dashboards, availability reporting and read-only infrastructure assessments. It also provides the foundation for controlled SLA provisioning without modifying existing monitoring configurations.

## Current Version

`1.0.0-beta.2`

## Implemented Features

- Environment-based configuration
- API token authentication
- Automatic API endpoint normalization
- Read-only API client
- Zabbix version detection
- SLA configuration discovery
- Associated service discovery
- Service coverage validation
- Structured JSON output
- Exception handling
- Native SLI collection
- Multiple reporting period support
- SLI matrix validation
- Service identifier consistency checks
- Native uptime and downtime indicators
- Error budget collection
- Weighted availability aggregation
- Component-based availability assessment
- Proxy environment aggregation
- Individual service availability indicators
- Current and previous month selection
- Historical reporting period support
- No-data handling
- Consolidated JSON output
- Automated aggregation unit tests
- Native environment file loading without python-dotenv
- Parameterized Linux external script wrapper
- Reusable Zabbix 7.0 template with a single JSON master item
- HTML reporting and SMTP diagnostics
- Annual report preview
- ICMP and Agent readiness assessment
- Existing service audit and dry-run repair planning
- Template inheritance and impact assessment
- Online and offline standardization planning

## Compatibility

| Component | Status |
|---|---|
| Zabbix 7.0 LTS (7.0.28) | SLA collection, readiness and standardization assessment validated |
| Zabbix 6.0 LTS (6.0.48) | Readiness and standardization assessment validated; full collector and template qualification pending |
| Zabbix 8.0 LTS | Pending validation |
| Python 3.6.8+ | Intended compatibility |
| Linux | Collector execution validated; full deployment validation pending |
| Windows | Development and validation |

## Installation

Create and activate a Python virtual environment before installing dependencies:

```bash
python -m venv .venv
# Linux
source .venv/bin/activate
python -m pip install -r requirements.txt
```

On Windows PowerShell, activate with `.\.venv\Scripts\Activate.ps1` before installing dependencies.

Copy `.env.example` to `.env` and configure the required environment variables.

## Usage

Display the collector version:

```bash
python main.py --version
```

Validate the environment configuration:

```bash
python main.py --test-config
```

Validate API connectivity and authentication:

```bash
python main.py --test-api
```

Validate SLA configuration and associated services:

```bash
python main.py --test-sla
```

### Native SLI Collection

Collect native SLA indicators:

```bash
python main.py --test-sli
```

Request multiple reporting periods:

```bash
python main.py --test-sli --periods 3
```

The collector retrieves native Zabbix SLI indicators,
including uptime, downtime, error budget and excluded
downtimes.

This diagnostic command returns native indicators without aggregation. Use `--json` for consolidated output.

### Consolidated JSON Output

Collect current month availability:

```bash
python main.py --json
```

Collect previous month availability:

```bash
python main.py --json --period previous
```

Collect monthly availability history:

```bash
python main.py --json --periods 3
```

### Reporting

The project includes HTML reporting, SMTP diagnostics and an annual report preview. Configure SMTP locally in `.env` before testing email delivery.

```bash
python main.py --test-smtp
python main.py --test-email
python main.py --json --periods 12 > sla_annual_test.json
python preview_annual.py sla_annual_test.json --year 2026
```

The year is an example; select the year corresponding to the collected periods. Annual reporting and SMTP delivery require validation in the target environment. The email test may send a message to the configured recipients.

### Unit Tests

```bash
python -m unittest discover -v
```

## SLA Readiness and Standardization

These tools assess infrastructure configuration before SLA provisioning. They do not create or modify Zabbix objects.

### Readiness Assessment

```bash
python preview_readiness.py --group MONITORING
python preview_readiness.py --group MONITORING --json > readiness_test.json
```

The assessment discovers host groups, infrastructure components, host tags, ICMP and Agent triggers, item keys, trigger expressions, recovery rules, dependencies and inheritance sources. Disabled hosts, classification conflicts and ambiguous triggers are identified for review.

### Infrastructure Classification

| Host tag | Purpose | Example |
|---|---|---|
| `PLATFORM` | Monitoring platform | `ZABBIX` |
| `COMPONENT` | Infrastructure role | `SERVER`, `DATABASE`, `FRONTEND`, `PROXY`, `GRAFANA` |
| `ENVIRONMENT` | Monitored environment | `EXAMPLE` |

The current classification uses host groups and existing tags. Conflicting environment sources require review; existing operational tags must be preserved.

### Trigger Tag Convention

| Tag | ICMP | Agent |
|---|---|---|
| `SLA_HOST` | `{HOST.HOST}` | `{HOST.HOST}` |
| `SLA_TYPE` | `ICMP` | `AGENT` |

ICMP discovery uses `icmpping`. Agent discovery includes `agent.ping`, `zabbix[host,agent,available]` and, where supported, `zabbix[host,active_agent,available]`. A discovered trigger is not necessarily suitable for SLA measurement. Expressions, recovery, dependencies and unknown states require review.

### Existing Service Audit and Repair Plan

```bash
python preview_provisioning.py --group MONITORING --audit
python preview_provisioning.py --group MONITORING --plan
python preview_provisioning.py --group MONITORING --plan --json > provisioning_plan.json
```

The audit compares existing service tags, problem tags and immediate parent hierarchy with the expected configuration. The plan proposes problem-tag corrections with rollback data. Missing services and other discrepancies remain pending or require manual review. No changes are applied.

### Standardization and Template Impact Assessment

```bash
python preview_standardization.py --group MONITORING
python preview_standardization.py --group MONITORING --json > standardization_test.json
```

The assessment identifies proposed host and trigger tag changes, classification conflicts, trigger selection exceptions and template inheritance impact. Impact counts are limited to objects visible to the API token. Hosts outside the candidate scope are reported; shared template changes are not applied.

Offline assessment uses an existing readiness export without contacting the API:

```bash
python preview_standardization.py --input readiness_test.json
```

Template impact cannot be verified offline.

### Measurement Boundaries

- The existing SLA collector measures ICMP availability through native Zabbix services.
- Agent readiness identifies configuration coverage, not measured Agent availability or SLI.
- Agent and ICMP dependencies can suppress events and affect independent SLA measurement.
- Automatic standardization, service creation, SLA creation and combined availability calculation are not implemented in this release.

## Security

- API token authentication
- Restricted API methods
- No Zabbix configuration changes
- Environment-based credential management
- SSL certificate verification enabled by default

Never commit credentials, API tokens, internal infrastructure information or production configuration files.

## Linux Deployment

Install the project under `/opt/zabbix/zabbix-sla-assessment/`.
Configure `.env` locally using `.env.example`. The native environment
loader supports simple key-value assignments and quoted values; it does
not support variable expansion or multiline values.

The wrapper uses `/usr/bin/python3` by default. Ensure the selected
interpreter has the required dependencies, or adjust the wrapper to
point to the project's virtual environment.

Copy `deployment/zabbix_sla_assessment.sh` to the configured Zabbix
ExternalScripts directory. Use LF line endings and grant the Zabbix
service account read and execute access. Restrict access to `.env`.

## Zabbix Integration

Import `templates/zabbix_sla_assessment.yaml` into Zabbix 7.0 and link
it to a host monitored by the server or proxy running the collector.

| Macro | Default |
|---|---|
| `{$SLA.REPORT.PERIOD}` | current |
| `{$SLA.REPORT.PERIODS}` | 1 |
| `{$SLA.UPDATE.INTERVAL}` | 1h |
| `{$SLA.HISTORY}` | 30d |

The template uses one External check item of type Text. No dependent
items are required. Grafana integration will consume the JSON output.

The consolidated SLI is weighted by recorded asset uptime and downtime.
It measures ICMP reachability, not end-to-end platform functionality.
Periods without valid data return a null SLI. Historical coverage
before service creation is not reconstructed.

## Grafana Integration

The project includes a reusable Grafana dashboard designed
to provide infrastructure availability, service level
management and operational reliability indicators.

### Dashboard

Location:

`dashboards/zabbix_platform_availability.json`

### Features

- Monthly SLA and SLO assessment.
- Infrastructure component availability.
- Proxy availability by environment.
- Error budget assessment.
- Exception-based service level monitoring.
- Current ICMP infrastructure connectivity.
- Selective connectivity status propagation.
- Dynamic inventory and pagination.

### Requirements

- Grafana with Dashboard schema v2 support.
- Grafana Zabbix datasource plugin.
- Business Text panel 6.3.0.
- Zabbix SLA Assessment collector.
- SLA JSON schema version 1.0.

### Installation

1. Install and configure the required Grafana plugins.
2. Import the dashboard JSON file.
3. Select the Zabbix datasource.
4. Validate infrastructure host groups.
5. Validate the SLA Assessment master item.
6. Confirm dashboard rendering and data freshness.

### Host Group Structure

    MONITORING/ZABBIX/FRONTEND
    MONITORING/ZABBIX/SERVER
    MONITORING/ZABBIX/DATABASE
    MONITORING/ZABBIX/PROXY/<ENVIRONMENT>
    MONITORING/GRAFANA/SERVER

### Required Items

Infrastructure hosts:

    ICMP ping

SLA collector host:

    Zabbix SLA Assessment: Raw data

Only one active SLA Assessment master item should be
available within the configured collector group per
datasource.

### Connectivity Policy

Monitoring Platform status:

- Zabbix Server
- Zabbix Database

Zabbix Infrastructure status:

- Zabbix Frontend
- Zabbix Server
- Zabbix Database

Independent connectivity status:

- Zabbix Proxies
- Grafana Server

Proxy and Grafana connectivity failures do not propagate
to the core monitoring platform status.

### Default Configuration

| Parameter | Value |
|---|---|
| Dashboard refresh | 1 minute |
| ICMP query window | 15 minutes |
| ICMP freshness threshold | 5 minutes |
| SLA query window | 24 hours |
| SLA freshness threshold | 90 minutes |
| Proxy pagination | 3 records |
| Exception pagination | 5 records |
| Error budget risk threshold | 80% |

### Limitations

ICMP reachability does not represent application health
or end-to-end service availability.

Grafana connectivity status is independent of core platform status.
Grafana may be included in the ICMP SLA when its service is configured
and associated with the SLA.

Error budget aggregation represents individual service
budgets and must not be interpreted as a single platform
downtime allowance.

## Release Preparation (Windows)

Update `VERSION`, `README.md` and `CHANGELOG.md`, then validate the Python files and run the tests:

```powershell
python -m compileall -q main.py modules preview_annual.py preview_provisioning.py preview_readiness.py preview_standardization.py
python -m unittest discover -v
powershell -ExecutionPolicy Bypass -File .\prepare-release.ps1
```

The PowerShell script prepares a versioned publication directory using an explicit file selection and integrity checks. Review all sensitive-information warnings and inspect the generated directory before uploading it manually through the repository web interface. Git CLI is not required.

Never publish `.env`, production assessment exports, logs, generated reports containing internal data or credentials.

## Roadmap

- Refine environment classification and trigger selection policies.
- Validate inherited trigger tag updates on supported Zabbix versions.
- Implement controlled standardization with explicit approval and rollback.
- Implement automatic service and SLA provisioning.
- Extend assessment and reporting to Agent and functional availability.
- Validate annual reporting, scheduling and production deployment.
- Validate Zabbix 8.0 compatibility.

## Project Status

Active development — Beta pre-release (`1.0.0-beta.2`).

Readiness and standardization assessment have been exercised on Zabbix 6.0 and 7.0 LTS. The new assessment tools remain read-only. Full production qualification and automated provisioning are pending.
