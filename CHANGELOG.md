# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0-alpha.4] - 2026-12-23

### Added

- Native environment file loader.
- Linux deployment support.
- Parameterized external script wrapper.
- Reusable Zabbix monitoring template.
- Configurable reporting period macros.
- Single JSON master item architecture.
- Linux deployment documentation.

### Changed

- Removed python-dotenv dependency.
- Simplified deployment requirements.
- Standardized external script execution.
- Simplified Zabbix data collection architecture.

### Pending

- Grafana dashboard integration.
- HTML and CSV reporting.
- SMTP notifications.
- Production release validation.

## [1.0.0-alpha.3] - 2026-12-23

### Added

- Availability aggregation module.
- Weighted infrastructure availability calculation.
- Component-based availability aggregation.
- Proxy environment aggregation.
- Individual service availability indicators.
- Current and previous month selection.
- Monthly availability history.
- Consolidated JSON schema 1.0.
- Service compliance classification.
- No-data handling.
- Automated aggregation unit tests.
- New --json and --period arguments.

### Changed

- Standardized numeric SLO representation.
- Standardized historical reporting structure.
- Improved service coverage validation.

### Validated

- Zabbix 7.0.28.
- Current and previous month collection.
- Multiple reporting periods.
- Component and environment aggregation.
- Historical periods without availability data.
- Aggregation unit tests.

### Pending

- Zabbix master and dependent items.
- Grafana dashboard integration.
- HTML and CSV reporting.
- SMTP notifications.
- Production deployment.

## [1.0.0-alpha.2] - 2026-12-23

### Added

- Native SLI collection using sla.getsli.
- Multiple reporting period support.
- SLI response structure validation.
- SLI matrix dimension validation.
- Duplicate service identifier validation.
- Service coverage consistency checks.
- UTC collection timestamp.
- New --test-sli command.
- New --periods argument.

### Validated

- Zabbix 7.0.28.
- Complete coverage of 20 services.
- Single and multiple reporting periods.
- Native uptime, downtime and error budget.
- Historical periods without availability data.

### Pending

- Availability aggregation.
- Consolidated JSON output.
- Grafana integration.
- Automated email reporting.
- Automated unit tests.

## [1.0.0-alpha.1] - 2026-12-23

### Added

- Initial project structure.
- Environment-based configuration.
- Automatic Zabbix API endpoint normalization.
- API token authentication.
- Zabbix version detection.
- Read-only API method restrictions.
- SLA configuration discovery.
- Associated service discovery.
- Expected service coverage validation.
- Structured JSON output.
- Configuration and API exception handling.
- Command-line validation options.

### Fixed

- Static method declaration for boolean configuration parsing.

### Validated

- Zabbix 7.0.28 API connectivity.
- API token authentication.
- Native SLA configuration discovery.
- Associated service discovery.

### Pending

- Native SLI collection.
- Availability aggregation.
- Automated reporting.
- Grafana integration.
- Automated unit tests.
- Production deployment.