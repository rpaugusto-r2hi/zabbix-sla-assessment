# Zabbix SLA Assessment

A lightweight Python-based solution for collecting and consolidating native Zabbix SLA indicators.

## Overview

Zabbix SLA Assessment provides a foundation for infrastructure availability reporting using native Zabbix Services and SLA capabilities.

The project is designed to support Grafana dashboards, automated reports and operational availability assessments.

## Current Version

`1.0.0-alpha.3`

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

## Compatibility

| Component | Status |
|---|---|
| Zabbix 7.0 LTS | Validated |
| Zabbix 6.0 LTS | Planned validation |
| Python 3.6.8+ | Intended compatibility |
| Linux | Planned production deployment |
| Windows | Development and validation |

## Installation

Create a Python virtual environment and install the dependencies:

```bash
python -m venv .venv
python -m pip install -r requirements.txt
```

Activate the virtual environment before installing dependencies.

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

Availability aggregation is not performed in this
release.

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

## Roadmap

- Native SLI collection
- Reporting period selection
- Availability aggregation
- JSON master item integration
- Grafana dashboards
- HTML and CSV reports
- SMTP notifications
- Automated scheduling
- Production deployment

## Project Status

Active development — Alpha release.

This version is intended for development and validation, not production deployment.