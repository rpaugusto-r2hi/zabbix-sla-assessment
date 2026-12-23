from datetime import datetime, timezone
from collections import defaultdict
import math


class Aggregator:

    SCHEMA_VERSION = "1.0"

    # ========================================
    # AVAILABILITY AGGREGATION
    # ========================================

    @staticmethod
    def summarize(rows, slo):

        valid = [
            row for row in rows
            if row["sli"] is not None
        ]

        uptime = sum(
            row["uptime_seconds"]
            for row in valid
        )

        downtime = sum(
            row["downtime_seconds"]
            for row in valid
        )

        compliant = sum(
            row["sli"] >= slo
            for row in valid
        )

        total = len(rows)

        return {
            "total_services": total,
            "valid_services": len(valid),
            "services_no_data": total - len(valid),
            "services_compliant": compliant,
            "services_non_compliant": (
                len(valid) - compliant
            ),
            "coverage_ratio": (
                100.0 * len(valid) / total
                if total else None
            ),
            "compliance_ratio": (
                100.0 * compliant / len(valid)
                if valid else None
            ),
            "sli": (
                100.0 * uptime / (uptime + downtime)
                if uptime + downtime else None
            ),
            "uptime_seconds": uptime,
            "downtime_seconds": downtime,
            "error_budget_seconds": (
                sum(
                    row["error_budget_seconds"]
                    for row in valid
                )
                if valid else None
            )
        }

    # ========================================
    # JSON CONTRACT
    # ========================================

    def build(self, raw, period="current"):

        sla = raw["sla"]

        if str(sla["period"]) != "2":

            raise ValueError(
                "Monthly SLA required"
            )

        if period not in ("current", "previous"):

            raise ValueError(
                "Invalid reporting period"
            )

        slo = float(sla["slo"])

        data = raw["sli"]

        services = {
            str(service["serviceid"]): service
            for service in raw["services"]
        }

        service_ids = list(
            map(str, data["serviceids"])
        )

        # ========================================
        # SERVICE IDENTIFIER VALIDATION
        # ========================================

        if (
            len(service_ids) != len(set(service_ids))
            or len(services) != len(raw["services"])
        ):

            raise ValueError(
                "Duplicate service identifiers"
            )

        if len(data["periods"]) != len(data["sli"]):

            raise ValueError(
                "Period count mismatch"
            )

        now = datetime.strptime(
            raw["collected_at"][:19],
            "%Y-%m-%dT%H:%M:%S"
        ).replace(
            tzinfo=timezone.utc
        ).timestamp()

        history = []

        selected = None

        reporting_periods = sorted(
            zip(data["periods"], data["sli"]),
            key=lambda entry: int(
                entry[0]["period_from"]
            )
        )

        # ========================================
        # REPORTING PERIOD PROCESSING
        # ========================================

        for reporting_period, matrix in reporting_periods:

            start = int(
                reporting_period["period_from"]
            )

            end = int(
                reporting_period["period_to"]
            )

            if (
                start >= end
                or len(matrix) != len(service_ids)
            ):

                raise ValueError(
                    "Invalid period or SLI matrix"
                )

            metrics = dict(
                zip(service_ids, matrix)
            )

            rows = []

            # ========================================
            # INDIVIDUAL SERVICE PROCESSING
            # ========================================

            for service_id, service in sorted(
                services.items()
            ):

                tags = {
                    tag["tag"]: tag["value"]
                    for tag in service["tags"]
                }

                metric = metrics.get(service_id)

                value = (
                    float(metric["sli"])
                    if metric else -1
                )

                uptime = (
                    int(metric["uptime"])
                    if metric else 0
                )

                downtime = (
                    int(metric["downtime"])
                    if metric else 0
                )

                # Validate native metrics

                if (
                    not math.isfinite(value)
                    or (
                        value != -1
                        and not 0 <= value <= 100
                    )
                    or min(uptime, downtime) < 0
                ):

                    raise ValueError(
                        "Invalid SLI metrics"
                    )

                valid = (
                    value >= 0
                    and uptime + downtime > 0
                )

                # ========================================
                # COMPLIANCE CLASSIFICATION
                # ========================================

                if not valid:

                    compliance_status = "NO_DATA"

                elif value >= slo:

                    compliance_status = "COMPLIANT"

                else:

                    compliance_status = "NON_COMPLIANT"

                rows.append({
                    "serviceid": service_id,
                    "name": service["name"],
                    "component": tags.get(
                        "COMPONENT", "UNKNOWN"
                    ).lower(),
                    "environment": tags.get(
                        "ENVIRONMENT", "UNKNOWN"
                    ).lower(),
                    "sli": (
                        value if valid else None
                    ),
                    "uptime_seconds": (
                        uptime if valid else None
                    ),
                    "downtime_seconds": (
                        downtime if valid else None
                    ),
                    "error_budget_seconds": (
                        int(metric["error_budget"])
                        if valid else None
                    ),
                    "excluded_downtimes": (
                        metric["excluded_downtimes"]
                        if metric else []
                    ),
                    "compliance_status": compliance_status
                })

            # ========================================
            # PERIOD METADATA
            # ========================================

            reference = datetime.fromtimestamp(
                (start + end) / 2,
                timezone.utc
            ).strftime("%Y-%m")

            if start <= now < end:

                period_status = "in_progress"

            elif end <= now:

                period_status = "closed"

            else:

                period_status = "future"

            partial = (
                any(
                    int(service["created_at"]) > start
                    for service in services.values()
                )
                or int(sla["effective_date"]) > start
            )

            period_info = {
                "reference": reference,
                "period_from": start,
                "period_to": end,
                "status": period_status,
                "partial": partial
            }

            summary = self.summarize(rows, slo)

            summary["expected_services"] = int(
                raw["coverage"]["expected_services"]
            )
            
            history.append({
                "period": period_info,
                "summary": summary
            })

            # ========================================
            # PERIOD SELECTION
            # ========================================

            if (
                period == "current"
                and start <= now < end
            ):

                selected = (
                    period_info,
                    rows,
                    summary
                )

            if (
                period == "previous"
                and end <= now
            ):

                selected = (
                    period_info,
                    rows,
                    summary
                )

        if selected is None:

            raise ValueError(
                "Requested period not returned"
            )

        period_info, rows, summary = selected

        if period == "previous":

            previous_confirmed = any(
                entry["period"]["period_from"]
                == period_info["period_to"]
                and entry["period"]["status"]
                == "in_progress"
                for entry in history
            )

            if not previous_confirmed:

                raise ValueError(
                    "Previous calendar month not confirmed"
                )

        # ========================================
        # COMPONENT AGGREGATION
        # ========================================

        components = defaultdict(list)

        environments = defaultdict(list)

        for row in rows:

            components[
                row["component"]
            ].append(row)

            if row["component"] == "proxy":

                environments[
                    row["environment"]
                ].append(row)

        # ========================================
        # COLLECTION COVERAGE
        # ========================================

        expected = raw["coverage"]["expected_services"]

        complete = (
            expected == len(services) == len(service_ids)
            and set(service_ids) == set(services)
            and summary["valid_services"] == expected
            and "unknown" not in components
            and "unknown" not in environments
        )

        summary["expected_services"] = expected

        # ========================================
        # FINAL JSON CONTRACT
        # ========================================

        return {
            "metadata": {
                "schema_version": self.SCHEMA_VERSION,
                "collector_version": raw[
                    "collector_version"
                ],
                "environment_id": raw["environment_id"],
                "zabbix_version": raw["zabbix_version"],
                "collected_at": raw["collected_at"],
                "collection_status": (
                    "success" if complete else "warning"
                )
            },
            "sla": dict(
                sla,
                slo=float(sla["slo"]),
                reporting_period="monthly"
            ),
            "period": period_info,
            "summary": summary,
            "components": {
                key: self.summarize(value, slo)
                for key, value in sorted(
                    components.items()
                )
            },
            "proxy_environments": {
                key: self.summarize(value, slo)
                for key, value in sorted(
                    environments.items()
                )
            },
            "services": rows,
            "history": history
        }