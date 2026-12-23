#!/usr/bin/env python3

import argparse
import json
import sys

from pathlib import Path
from datetime import datetime, timezone

from modules.config import Config
from modules.zabbix_api import ZabbixAPI
from modules.sla_collector import SLACollector
from modules.exceptions import AssessmentError
from modules.aggregator import Aggregator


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


if __name__ == "__main__":

    sys.exit(main())