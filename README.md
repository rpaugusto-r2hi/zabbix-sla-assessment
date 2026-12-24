# Zabbix SLA Assessment

A lightweight Python-based solution for collecting and consolidating native Zabbix SLA indicators.

## Overview

Zabbix SLA Assessment provides a foundation for infrastructure availability reporting using native Zabbix Services and SLA capabilities.

The project is designed to support Grafana dashboards, automated reports and operational availability assessments.

## Current Version

`1.0.0-alpha.4`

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

## Compatibility

| Component | Status |
|---|---|
| Zabbix 7.0 LTS | Validated |
| Zabbix 6.0 LTS | Planned validation |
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

### Unit Tests

```bash
python -m unittest discover -v
```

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

Grafana infrastructure connectivity is independent of
the Zabbix infrastructure SLA scope.

Error budget aggregation represents individual service
budgets and must not be interpreted as a single platform
downtime allowance.

## Roadmap

- HTML and CSV reports
- SMTP notifications
- Automated scheduling
- Extended tests and production release validation

## Project Status

Active development — Alpha release.

This pre-release supports Linux deployment and Zabbix integration for validation. Full production qualification, Zabbix 6.0 compatibility and Grafana integration remain pending.