from pathlib import Path
from string import Template
from html import escape
from datetime import datetime, timezone
import math


class HTMLReport:

    GREEN = "#22a06b"
    RED = "#ef4444"
    YELLOW = "#b58900"
    GRAY = "#64748b"

    COMPONENT_ORDER = {
        "frontend": 0,
        "server": 1,
        "database": 2,
        "proxy": 3,
        "grafana": 4
    }

    def __init__(self, template_path=None):

        base_dir = Path(__file__).resolve().parent.parent

        self.template_path = (
            Path(template_path)
            if template_path
            else base_dir / "templates" / "email" / "sla_report.html"
        )

    @staticmethod
    def _number(value):

        if value is None or value == "":
            return None

        try:

            result = float(value)

            return result if math.isfinite(result) else None

        except (ValueError, TypeError):

            return None

    @classmethod
    def _percentage(cls, value):

        number = cls._number(value)

        if number is None:
            return "N/A"

        return "{:.2f}%".format(number)

    @classmethod
    def _duration(cls, value):

        number = cls._number(value)

        if number is None or number < 0:
            return "N/A"

        seconds = int(number)

        days, seconds = divmod(seconds, 86400)
        hours, seconds = divmod(seconds, 3600)
        minutes, seconds = divmod(seconds, 60)

        parts = []

        if days:
            parts.append("{}d".format(days))

        if hours:
            parts.append("{}h".format(hours))

        if minutes:
            parts.append("{}m".format(minutes))

        if seconds:
            parts.append("{}s".format(seconds))

        return " ".join(parts) or "0s"

    @staticmethod
    def _text(value):

        if value is None:
            return "N/A"

        return escape(str(value), quote=True)

    def _service_status(self, service, slo):

        sli = self._number(service.get("sli"))

        status = str(
            service.get("compliance_status", "")
        ).upper()

        if sli is None or status == "NO_DATA":

            return "No Data", self.GRAY

        if slo is None:

            return "Unknown", self.GRAY

        if sli < slo or status == "NON_COMPLIANT":

            return "Below SLO", self.RED

        if status == "COMPLIANT":

            return "Compliant", self.GREEN

        return "Unknown", self.GRAY

    def _sort_services(self, services):

        return sorted(
            services,
            key=lambda service: (
                str(service.get("environment") or "").upper(),

                self.COMPONENT_ORDER.get(
                    str(service.get("component") or "").lower(),
                    99
                ),

                str(service.get("name") or "").upper()
            )
        )

    def _service_rows(self, services, slo):

        rows = []

        for index, service in enumerate(
            self._sort_services(services)
        ):

            status, color = self._service_status(
                service, slo
            )

            customer = self._text(
                str(service.get("environment") or "Unknown").upper()
            )

            name = self._text(
                service.get("name")
            )

            component = self._text(
                str(service.get("component") or "Unknown").title()
            )

            sli = self._percentage(
                service.get("sli")
            )

            downtime = (
                "N/A"
                if status == "No Data"
                else self._duration(
                    service.get("downtime_seconds")
                )
            )

            background = (
                "#f4f6f8"
                if index % 2 == 0
                else "#ffffff"
            )

            rows.append(f"""
<tr style="background:{background};">

    <td>{customer}</td>

    <td style="font-weight:bold;">
        {name}
    </td>

    <td>{component}</td>

    <td style="color:{color};font-weight:bold;">
        {sli}
    </td>

    <td>{downtime}</td>

    <td style="color:{color};">
        {status}
    </td>

</tr>
""")

        if not rows:

            return """
<tr>
    <td colspan="6" style="text-align:center;color:#64748b;">
        No service availability data.
    </td>
</tr>
"""

        return "\n".join(rows)

    def build(self, data):

        metadata = data.get("metadata", {})
        sla = data.get("sla", {})
        period = data.get("period", {})
        summary = data.get("summary", {})
        services = data.get("services", [])

        if metadata.get("collection_status") == "error":

            raise ValueError(
                "Cannot generate report from failed SLA collection"
            )

        if not summary or not sla or not period:

            raise ValueError("Invalid SLA report data")

        if not isinstance(services, list):

            raise ValueError("Invalid service inventory")

        slo = self._number(sla.get("slo"))
        sli = self._number(summary.get("sli"))

        expected = summary.get("expected_services")
        valid = summary.get("valid_services")
        compliant = summary.get("services_compliant")

        statuses = [
            self._service_status(service, slo)[0]
            for service in services
        ]

        violations = statuses.count("Below SLO")

        unknown = (
            statuses.count("No Data") +
            statuses.count("Unknown")
        )

        complete = (
            metadata.get("collection_status") == "success"
            and expected is not None
            and expected > 0
            and valid == expected
            and len(services) == expected
            and unknown == 0
            and self._number(
                summary.get("coverage_ratio")
            ) == 100
        )

        if violations > 0:

            assessment_status = (
                "{} service(s) below the configured SLO."
                .format(violations)
            )

            assessment_color = self.RED

        elif not complete:

            assessment_status = (
                "Incomplete assessment. "
                "Review service coverage and collection status."
            )

            assessment_color = self.YELLOW

        else:

            assessment_status = (
                "All {} services are compliant "
                "with the configured SLO."
                .format(compliant)
            )

            assessment_color = self.GREEN

        sli_color = self.GRAY

        if sli is not None and slo is not None:

            if sli < slo:

                sli_color = self.RED

            elif complete:

                sli_color = self.GREEN

            else:

                sli_color = self.YELLOW

        compliance_color = assessment_color

        period_status = (
            "In progress"
            if period.get("status") == "in_progress"
            else "Closed"
        )

        if period.get("partial"):

            period_status += " / Partial"

        generated_at = datetime.now(
            timezone.utc
        ).strftime("%Y-%m-%d %H:%M:%S UTC")

        template = Template(
            self.template_path.read_text(
                encoding="utf-8"
            )
        )

        return template.substitute({

            "environment": self._text(
                metadata.get("environment_id")
            ),

            "reference": self._text(
                period.get("reference")
            ),

            "period_status": period_status,

            "generated_at": generated_at,

            "collector_version": self._text(
                metadata.get("collector_version")
            ),

            "sli": self._percentage(sli),

            "slo": self._percentage(slo),

            "sli_color": sli_color,

            "compliance": "{}/{}".format(
                compliant if compliant is not None else "N/A",
                expected if expected is not None else "N/A"
            ),

            "compliance_color": compliance_color,

            "downtime": (
                self._duration(
                    summary.get("downtime_seconds")
                )
                if valid and valid > 0
                else "N/A"
            ),

            "coverage": "{}/{}".format(
                valid if valid is not None else "N/A",
                expected if expected is not None else "N/A"
            ),

            "service_rows": self._service_rows(
                services, slo
            ),

            "assessment_status": assessment_status,

            "assessment_color": assessment_color

        })