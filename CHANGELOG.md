# Changelog

All notable changes to this project will be documented in this file.

## [1.0.0-beta.2] - 2026-12-30

### Added

- Infrastructure discovery based on root host groups.
- Host component and environment classification.
- ICMP and Zabbix Agent readiness assessment.
- Host and trigger tag validation.
- Existing SLA service configuration audit.
- Service hierarchy validation.
- Provisioning and repair planning in dry-run mode.
- Trigger inheritance and dependency assessment.
- Template impact assessment.
- Identification of affected hosts outside the SLA scope.
- Standardization planning.
- Offline assessment using JSON input.
- Console and structured JSON output.

### Validated

- Zabbix 6.0.48 LTS.
- Zabbix 7.0.28 LTS.
- Infrastructure discovery.
- ICMP and Agent trigger discovery.
- Template inheritance inspection.
- Standardization assessment.

### Security

- Read-only API operations.
- No automatic template modifications.
- No automatic trigger or host configuration changes.
- No automatic SLA provisioning.

### Known Limitations

- Environment classification requires further refinement.
- Inherited trigger tag updates require validation.
- Agent SLA calculation is not yet implemented.
- Automatic standardization and provisioning remain pending.

## [1.0.0-alpha.5] - 2026-12-24

### Added

- Grafana dashboard integration.
- Monthly SLA Overview.
- Component Availability assessment.
- Proxy Availability by Environment.
- Error Budget assessment.
- Service Level Exceptions.
- Monitoring Infrastructure Connectivity map.
- Grafana infrastructure connectivity monitoring.
- Dynamic asset inventory.
- Dynamic pagination for proxy environments and service exceptions.

### Changed

- Introduced selective connectivity status propagation
  based on infrastructure component criticality.
- Standardized dashboard layout, typography and colors.
- Improved responsive panel rendering.
- Centralized SLA visualization through a shared dashboard
  datasource.
- Removed environment-specific dashboard dependencies.

### Removed

- Historical ICMP connectivity timeline.
- End-to-end connectivity indicators based exclusively on ICMP.
- Hardcoded infrastructure inventory.
- Customer-specific branding and identifiers.

### Compatibility

- SLA JSON schema 1.0.
- Grafana Dashboard schema v2.
- Business Text panel 6.3.0.
- Existing alpha.4 collector integration.

### Known Limitations

- ICMP monitoring represents network reachability only.
- Dynamic inventory cannot identify assets completely absent
  from the datasource.
- Error budget behavior under real downtime scenarios
  requires additional validation.
- Dashboard rendering and pagination require validation
  in the target Grafana environment.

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