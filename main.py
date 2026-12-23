#!/usr/bin/env python3

import argparse
import json
import sys

from pathlib import Path

from modules.config import Config
from modules.zabbix_api import ZabbixAPI
from modules.sla_collector import SLACollector
from modules.exceptions import AssessmentError


BASE_DIR = Path(__file__).resolve().parent

VERSION = (
    BASE_DIR / "VERSION"
).read_text().strip()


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

    parser.add_argument(
        "--env-file",
        default=None
    )

    return parser.parse_args()


def print_json(data):

    print(
        json.dumps(
            data,
            indent=2,
            ensure_ascii=False
        )
    )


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

    except AssessmentError as error:

        print_json({
            "collector_version": VERSION,
            "collection_status": "error",
            "error_type": error.error_type,
            "error": str(error)
        })

        return 1

    except Exception as error:

        print_json({
            "collector_version": VERSION,
            "collection_status": "error",
            "error_type": "UNEXPECTED_ERROR",
            "error": type(error).__name__
        })

        return 1

    finally:

        if api is not None:
            api.close()


if __name__ == "__main__":

    sys.exit(main())