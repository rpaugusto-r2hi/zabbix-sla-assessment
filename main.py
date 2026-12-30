#!/usr/bin/env python3

import argparse
import json
import sys

from pathlib import Path
from datetime import datetime, timezone
from html import escape

from modules.config import Config, SMTPConfig
from modules.zabbix_api import ZabbixAPI
from modules.sla_collector import SLACollector
from modules.exceptions import AssessmentError
from modules.aggregator import Aggregator
from modules.smtp_client import SMTPClient

BASE_DIR = Path(__file__).resolve().parent

VERSION = (
    BASE_DIR / "VERSION"
).read_text().strip()


# ========================================
# COMMAND LINE
# ========================================

def parse_args():

    parser = argparse.ArgumentParser(
        description="Zabbix SLA Assessment"
    )

    group = parser.add_mutually_exclusive_group(
        required=True
    )

    group.add_argument(
        "--version",
        action="version",
        version=VERSION
    )

    group.add_argument(
        "--test-config",
        action="store_true"
    )

    group.add_argument(
        "--test-api",
        action="store_true"
    )

    group.add_argument(
        "--test-sla",
        action="store_true"
    )

    group.add_argument(
        "--test-sli",
        action="store_true"
    )
    
    group.add_argument(
        "--test-smtp",
        action="store_true",
        help="Validate SMTP connectivity and authentication"
    )

    group.add_argument(
        "--test-email",
        action="store_true",
        help="Send an SMTP integration test email"
    )

    parser.add_argument(
        "--periods",
        type=int,
        choices=range(1, 13),
        default=1,
        metavar="1-12",
        help="Number of SLA reporting periods"
    )

    parser.add_argument(
        "--env-file",
        default=None
    )
    
    group.add_argument(
        "--json",
        action="store_true",
        help="Generate consolidated SLA JSON"
    )

    parser.add_argument(
        "--period",
        choices=("current", "previous"),
        default=None,
        help="SLA reporting period"
    )

    return parser.parse_args()


# ========================================
# JSON OUTPUT
# ========================================

def print_json(data):

    print(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False
        )
    )


# ========================================
# MAIN
# ========================================

def main():

    args = parse_args()

    api = None

    try:

        config = Config(args.env_file)

        # SMTP tests must run before Zabbix validation or API access.
        if args.test_smtp or args.test_email:
            try:
                if args.test_smtp:
                    result = test_smtp()
                else:
                    result = test_email(config.environment_id, VERSION)

                print_json(result)
                return 0 if result.get("smtp_status") == "success" else 1

            except Exception as error:
                print_json({
                    "collector_version": VERSION,
                    "smtp_status": "error",
                    "error_type": type(error).__name__,
                    "smtp_code": getattr(error, "smtp_code", None),
                    "error": str(error)
                })
                return 1

        config.validate_zabbix()

        # ========================================
        # TEST CONFIGURATION
        # ========================================

        if args.test_config:

            print_json({
                "collector_version": VERSION,
                "environment_id": config.environment_id,
                "zabbix_url": config.zabbix_url,
                "zabbix_timeout": config.zabbix_timeout,
                "verify_ssl": config.zabbix_verify_ssl,
                "token_configured": bool(
                    config.zabbix_token
                ),
                "sla_name": config.sla_name,
                "expected_services": (
                    config.sla_expected_services
                ),
                "configuration_status": "success"
            })

            return 0

        # ========================================
        # ZABBIX CONNECTION
        # ========================================

        api = ZabbixAPI(config)

        version = api.get_version()

        api.validate_version()

        collector = SLACollector(api, config)

        # ========================================
        # TEST API
        # ========================================

        if args.test_api:

            api.call(
                "sla.get",
                {
                    "output": ["slaid"],
                    "limit": 1
                }
            )

            print_json({
                "collector_version": VERSION,
                "environment_id": config.environment_id,
                "zabbix_version": version,
                "authentication": "success",
                "connection_status": "success"
            })

            return 0
        
        # ========================================
        # CONSOLIDATED JSON COLLECTION
        # ========================================

        if args.json:

            sla = collector.get_sla()

            services = collector.get_services(
                sla["slaid"]
            )

            service_ids = [
                service["serviceid"]
                for service in services
            ]

            period = (
                args.period or config.report_period
            )

            requested_periods = max(
                args.periods,
                2 if period == "previous" else 1
            )

            sli = collector.get_sli(
                sla_id=sla["slaid"],
                service_ids=service_ids,
                periods=requested_periods
            )

            raw_data = {
                "collector_version": VERSION,
                "environment_id": config.environment_id,
                "zabbix_version": version,
                "collected_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "sla": sla,
                "coverage": {
                    "expected_services": (
                        config.sla_expected_services
                    )
                },
                "services": services,
                "sli": sli
            }

            aggregator = Aggregator()

            result = aggregator.build(
                raw_data,
                period=period
            )

            print(
                json.dumps(
                    result,
                    ensure_ascii=False,
                    separators=(",", ":"),
                    allow_nan=False
                )
            )

            return 0

        # ========================================
        # TEST SLA
        # ========================================

        if args.test_sla:

            sla = collector.get_sla()

            services = collector.get_services(
                sla["slaid"]
            )

            expected = config.sla_expected_services
            discovered = len(services)

            coverage_status = (
                "success"
                if discovered == expected
                else "warning"
            )

            print_json({
                "collector_version": VERSION,
                "environment_id": config.environment_id,
                "zabbix_version": version,
                "sla": sla,
                "coverage": {
                    "expected_services": expected,
                    "discovered_services": discovered,
                    "coverage_status": coverage_status
                },
                "services": services
            })

            return 0 if discovered == expected else 1

        # ========================================
        # TEST SLI COLLECTION
        # ========================================

        if args.test_sli:

            sla = collector.get_sla()

            services = collector.get_services(
                sla["slaid"]
            )

            service_ids = [
                service["serviceid"]
                for service in services
            ]

            sli = collector.get_sli(
                sla_id=sla["slaid"],
                service_ids=service_ids,
                periods=args.periods
            )

            expected = config.sla_expected_services
            discovered = len(services)
            returned = len(sli["serviceids"])

            expected_ids = set(map(str, service_ids))

            returned_ids = set(
                map(str, sli["serviceids"])
            )

            missing_ids = sorted(
                expected_ids - returned_ids
            )

            unexpected_ids = sorted(
                returned_ids - expected_ids
            )

            coverage_status = (
                "success"
                if expected == discovered == returned
                and not missing_ids
                and not unexpected_ids
                else "warning"
            )

            print_json({
                "collector_version": VERSION,
                "environment_id": config.environment_id,
                "zabbix_version": version,
                "collected_at": datetime.now(
                    timezone.utc
                ).isoformat(),
                "collection_status": "success",
                "sla": {
                    "slaid": sla["slaid"],
                    "name": sla["name"],
                    "slo": float(sla["slo"]),
                    "period": sla["period"],
                    "timezone": sla["timezone"],
                    "effective_date": sla["effective_date"]
                },
                "coverage": {
                    "expected_services": expected,
                    "discovered_services": discovered,
                    "returned_services": returned,
                    "requested_periods": args.periods,
                    "returned_periods": len(
                        sli["periods"]
                    ),
                    "missing_serviceids": missing_ids,
                    "unexpected_serviceids": unexpected_ids,
                    "coverage_status": coverage_status
                },
                "services": services,
                "sli": sli
            })

            return 0 if coverage_status == "success" else 1

    # ========================================
    # CONTROLLED EXCEPTIONS
    # ========================================

    except AssessmentError as error:

        print_json({
            "collector_version": VERSION,
            "collection_status": "error",
            "error_type": error.error_type,
            "error": str(error)
        })

        return 1

    # ========================================
    # UNEXPECTED EXCEPTIONS
    # ========================================

    except Exception as error:

        print_json({
            "collector_version": VERSION,
            "collection_status": "error",
            "error_type": "UNEXPECTED_ERROR",
            "exception": type(error).__name__
        })

        return 1

    finally:

        if api is not None:

            api.close()

# ==========================================
# SMTP CLIENT
# ==========================================

def create_smtp_client(config):

    return SMTPClient(
        host=config.host,
        port=config.port,
        username=config.username,
        password=config.password,
        timeout=config.timeout,
        starttls=config.starttls,
        verify_ssl=config.verify_ssl
    )


# ==========================================
# SMTP CONNECTION TEST
# ==========================================

def test_smtp():

    config = SMTPConfig()

    config.validate()

    client = create_smtp_client(config)

    result = client.test_connection()

    return {
        **config.summary(),
        **result
    }


# ==========================================
# SMTP EMAIL TEST
# ==========================================

def test_email(environment_id, version):

    config = SMTPConfig()

    config.validate(require_email=True)

    client = create_smtp_client(config)

    generated_at = datetime.now(
        timezone.utc
    ).strftime("%Y-%m-%d %H:%M:%S UTC")

    subject = (
        f"[{environment_id}] "
        f"{config.subject_prefix} | SMTP Test"
    )

    html_body = f"""
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
</head>

<body style="
    margin:0;
    padding:20px;
    background:#f4f6f8;
    font-family:Arial,sans-serif;
    color:#263238;
">

<table width="100%"
       cellpadding="0"
       cellspacing="0"
       role="presentation">

<tr>
<td align="center">

<table width="100%"
       cellpadding="0"
       cellspacing="0"
       role="presentation"
       style="
           max-width:680px;
           background:#ffffff;
           border:1px solid #dce3ea;
       ">

<tr>
<td style="
    background:#1f4f8a;
    padding:24px;
    color:#ffffff;
">

    <div style="
        font-size:24px;
        font-weight:bold;
    ">
        Zabbix SLA Assessment
    </div>

    <div style="
        font-size:13px;
        margin-top:6px;
    ">
        SMTP Integration Test
    </div>

</td>
</tr>

<tr>
<td style="padding:24px;">

    <h2 style="
        color:#22a06b;
        font-size:20px;
        margin:0 0 16px 0;
    ">
        Email Delivery Test
    </h2>

    <p style="font-size:14px;">
        This message was generated to validate
        the automated reporting configuration.
    </p>

    <table width="100%"
           cellpadding="10"
           cellspacing="0"
           style="
               border-collapse:collapse;
               font-size:13px;
           ">

        <tr style="background:#f0f5fa;">
            <td>Environment</td>
            <td>
                <strong>{escape(str(environment_id))}</strong>
            </td>
        </tr>

        <tr>
            <td>Collector version</td>
            <td>{escape(str(version))}</td>
        </tr>

        <tr style="background:#f0f5fa;">
            <td>Module</td>
            <td>SMTP Client</td>
        </tr>

        <tr>
            <td>Report type</td>
            <td>Integration test</td>
        </tr>

        <tr style="background:#f0f5fa;">
            <td>Generated at</td>
            <td>{generated_at}</td>
        </tr>

    </table>

    <p style="
        margin-top:20px;
        font-size:13px;
        color:#607080;
    ">
        No production SLA data is included
        in this message.
    </p>

</td>
</tr>

<tr>
<td style="
    background:#edf3f8;
    padding:16px 24px;
    font-size:11px;
    color:#40566b;
">

    Automated message<br>
    SRE Monitoring and Observability

</td>
</tr>

</table>

</td>
</tr>

</table>

</body>
</html>
"""

    result = client.send(
        sender=config.sender,
        recipients=config.recipients,
        cc=config.cc,
        subject=subject,
        html_body=html_body,
        text_body=(
            "Zabbix SLA Assessment - SMTP Integration Test\n"
            f"Environment: {environment_id}\n"
            f"Collector version: {version}\n"
            f"Generated at: {generated_at}\n"
            "No production SLA data is included."
        )
    )

    return {
        "environment_id": environment_id,
        "collector_version": version,
        "report_type": "smtp_test",
        **result
    }

if __name__ == "__main__":

    sys.exit(main())